"""Variants of the reference coupled product-graph LP, for redteam checks.

All variants build exactly the reference LP (method/geco_lp.py helpers) and
then change one thing:

  --seed S             random permutation of LP columns and rows (the only
                       source of run-to-run variation a deterministic LP has)
  --uncoupled          drop the opposite-edge coupling rows (key idea removed)
  --geo-weight W       weight of the edge-length term in the cost (0 = off)
  --feature-noise S    Gaussian noise on both descriptor sets (weaker
                       descriptors, an under-trained feature extractor)
  --resolve-coupling   substitute coupling equalities into the LP before
                       solving (the paper's Sec. C.2 problem-size reduction);
                       same LP optimum, fewer variables
  --topk K             keep only product edges whose endpoints are among the
                       K descriptor-nearest target vertices of each source
                       vertex (candidate pruning)

The artifact format is the one the gym's evaluator reads (vertex_map plus
optional diagnostics). Decoding follows the reference: per-vertex argmax of
LP votes.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix, csr_matrix, vstack

from data.synthetic_mesh import ensure_default_dataset, load_pair
from method import geco_lp as G


def _merge_coupling(coupling: csr_matrix, n: int):
    """Union-find over x_a - x_b = 0 rows; single-entry rows force x = 0."""
    parent = list(range(n))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    forced_zero = np.zeros(n, dtype=bool)
    coupling = coupling.tocsr()
    for r in range(coupling.shape[0]):
        start, end = coupling.indptr[r], coupling.indptr[r + 1]
        cols = coupling.indices[start:end]
        vals = coupling.data[start:end]
        if len(cols) == 1:
            forced_zero[cols[0]] = True
        elif len(cols) == 2 and np.isclose(vals[0], -vals[1]):
            ra, rb = find(int(cols[0])), find(int(cols[1]))
            if ra != rb:
                parent[rb] = ra
        else:
            raise ValueError("unexpected coupling row structure")
    roots = np.array([find(i) for i in range(n)])
    # A class is forced to zero if any member is.
    zero_roots = set(roots[forced_zero].tolist())
    keep_roots = sorted(set(roots.tolist()) - zero_roots)
    root_to_col = {r: j for j, r in enumerate(keep_roots)}
    col_of = np.array([root_to_col.get(int(r), -1) for r in roots])
    return col_of, len(keep_roots)


def solve(
    pair_path: str,
    name: str,
    coupled: bool = True,
    seed: int | None = None,
    geo_weight: float = 0.25,
    feature_noise: float = 0.0,
    resolve_coupling: bool = False,
    topk: int | None = None,
) -> dict:
    pair = load_pair(pair_path)
    rng = np.random.default_rng(0 if seed is None else seed)
    sf = pair.source_features.astype(float).copy()
    tf = pair.target_features.astype(float).copy()
    if feature_noise > 0:
        sf = sf + rng.normal(0.0, feature_noise, size=sf.shape)
        tf = tf + rng.normal(0.0, feature_noise, size=tf.shape)

    target_edges = G._target_extended_edges(pair.target_faces, len(pair.target_vertices))
    variables, by_face_edge_target = G._build_variables(pair.source_faces, target_edges)
    n_var = len(variables)

    costs = np.zeros(n_var, dtype=float)
    for i, var in enumerate(variables):
        endpoint_cost = np.linalg.norm(sf[var.src_u] - tf[var.tgt_u]) + np.linalg.norm(
            sf[var.src_v] - tf[var.tgt_v]
        )
        src_len = np.linalg.norm(pair.source_vertices[var.src_u] - pair.source_vertices[var.src_v])
        tgt_len = np.linalg.norm(pair.target_vertices[var.tgt_u] - pair.target_vertices[var.tgt_v])
        costs[i] = endpoint_cost + geo_weight * abs(src_len - tgt_len)

    flow = G._flow_constraints(variables, pair.source_faces, len(pair.target_vertices)).tocsr()
    inject, b_inject = G._injectivity_constraints(variables, pair.source_faces)
    inject = inject.tocsr()
    coupling = G._coupling_constraints(pair.source_faces, target_edges, by_face_edge_target).tocsr()

    # Column map from original variables to solved LP columns (-1 = fixed 0).
    col_of = np.arange(n_var)
    n_cols = n_var
    if topk is not None:
        d = np.linalg.norm(sf[:, None, :] - tf[None, :, :], axis=2)
        cand = np.zeros_like(d, dtype=bool)
        for s in range(d.shape[0]):
            cand[s, np.argsort(d[s])[:topk]] = True
        keep = np.array([cand[v.src_u, v.tgt_u] and cand[v.src_v, v.tgt_v] for v in variables])
        col_of = np.where(keep, np.cumsum(keep) - 1, -1)
        n_cols = int(keep.sum())

    blocks = [flow, inject]
    rhs = [np.zeros(flow.shape[0]), b_inject]
    if coupled and not resolve_coupling:
        blocks.append(coupling)
        rhs.append(np.zeros(coupling.shape[0]))
    a_full = vstack(blocks).tocsr()
    b_full = np.concatenate(rhs)

    if coupled and resolve_coupling:
        merged, n_merged = _merge_coupling(coupling, n_var)
        if topk is not None:
            # a class survives only if every member survives pruning
            dead = set(merged[col_of < 0].tolist()) - {-1}
            alive = sorted(set(merged.tolist()) - dead - {-1})
            remap = {c: j for j, c in enumerate(alive)}
            merged = np.array([remap.get(int(c), -1) for c in merged])
            n_merged = len(alive)
        col_of = merged
        n_cols = n_merged

    # Projection P (n_var x n_cols): x_full = P x_reduced.
    keep_idx = np.where(col_of >= 0)[0]
    proj = coo_matrix(
        (np.ones(len(keep_idx)), (keep_idx, col_of[keep_idx])), shape=(n_var, n_cols)
    ).tocsr()
    a_red = (a_full @ proj).tocsr()
    a_red.eliminate_zeros()
    c_red = proj.T @ costs
    # drop empty rows with zero rhs
    nz_rows = np.diff(a_red.indptr) > 0
    if np.any(~nz_rows & (np.abs(b_full) > 0)):
        raise RuntimeError("pruning removed every candidate of a source edge")
    a_red = a_red[nz_rows]
    b_red = b_full[nz_rows]

    perm_c = np.arange(n_cols)
    perm_r = np.arange(a_red.shape[0])
    if seed is not None:
        perm_c = rng.permutation(n_cols)
        perm_r = rng.permutation(a_red.shape[0])
    a_solve = a_red[perm_r][:, perm_c]
    b_solve = b_red[perm_r]
    c_solve = c_red[perm_c]

    res = linprog(
        c_solve,
        A_eq=a_solve,
        b_eq=b_solve,
        bounds=(0.0, 1.0),
        method="highs",
        options={"presolve": True},
    )
    if not res.success:
        raise RuntimeError(f"LP failed: {res.message}")
    x_red = np.empty(n_cols)
    x_red[perm_c] = res.x
    x = proj @ x_red

    max_fractionality = float(np.max(np.minimum(x_red, 1.0 - x_red)))
    votes = np.zeros((len(pair.source_vertices), len(pair.target_vertices)))
    for val, var in zip(x, variables):
        if val <= 1e-7:
            continue
        votes[var.src_u, var.tgt_u] += val
        votes[var.src_v, var.tgt_v] += val
    vertex_map = votes.argmax(axis=1).astype(int)
    return {
        "method": name,
        "pair": pair.name,
        "status": res.message,
        "objective": float(res.fun),
        "num_variables": int(n_cols),
        "num_constraints": int(a_solve.shape[0]),
        "max_fractionality": max_fractionality,
        "is_integral": bool(max_fractionality <= 1e-6),
        "variant": {
            "coupled": coupled,
            "seed": seed,
            "geo_weight": geo_weight,
            "feature_noise": feature_noise,
            "resolve_coupling": resolve_coupling,
            "topk": topk,
        },
        "vertex_map": vertex_map.tolist(),
    }


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--data", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--uncoupled", action="store_true")
    p.add_argument("--seed", type=int, default=None)
    p.add_argument("--geo-weight", type=float, default=0.25)
    p.add_argument("--feature-noise", type=float, default=0.0)
    p.add_argument("--resolve-coupling", action="store_true")
    p.add_argument("--topk", type=int, default=None)
    a = p.parse_args()
    ensure_default_dataset(a.data)
    out = solve(
        a.data,
        a.name,
        coupled=not a.uncoupled,
        seed=a.seed,
        geo_weight=a.geo_weight,
        feature_noise=a.feature_noise,
        resolve_coupling=a.resolve_coupling,
        topk=a.topk,
    )
    Path(a.output).parent.mkdir(parents=True, exist_ok=True)
    Path(a.output).write_text(json.dumps(out, indent=2) + "\n")
    print(f"{a.name}: map={out['vertex_map']} nvar={out['num_variables']} frac={out['max_fractionality']:.3g}")


if __name__ == "__main__":
    main()
