"""GeCo3D: geometrically consistent shape matching as a coupled product-graph LP.

Implements the paper's formalism (Roetzer & Bernard, Sec. 4 and supp. A-C):

* every source triangle (f = (a, b, c), outward oriented) is one surface
  cycle a -> b -> c -> a;
* the product graph of a cycle with the target shape graph has one vertex
  per (cycle vertex, target vertex) and one edge per (cycle edge, target
  edge or target self-edge) -- the extended edge set E_Y^+ (Def. 7, Eq. 5-6);
* P x = 0: flow conservation in every product graph (the cycle is matched
  to a closed walk in the target);
* S x = 1: each cycle edge is matched exactly once (Eq. 4, Def. 10);
* L x = 0: a product edge of cycle i that matches source edge (u, v) to
  target edge (y, y') is glued to the product edge of the neighbouring cycle
  j matching the opposite source edge (v, u) to the opposite target edge
  (y', y) (Eq. 3/7, Def. 9/11). Source boundary edges stay uncoupled
  (Def. 12), which is what makes partial source shapes possible.
* As in the paper's experiments (supp. C.2) the coupling equalities are
  resolved during construction: each coupled pair of columns is merged into
  one column, which is an equivalent LP with about half the variables. The
  injectivity rows of both opposite edges coincide after merging; one is kept.
* Matching cost of a product edge (Fig. 5 / upstream DeformationEnergy):
  0.5 * (||f_u - g_y|| + ||f_v - g_y'||) with per-vertex descriptors f, g.
* The LP relaxation (x in [0, 1]) is solved with HiGHS. The vertex map is
  read off the (normally integral) solution: every source vertex takes the
  target vertex with the largest LP mass among the product edges touching it.

The paper's optional distortion bound (supp. C.1, duplicated product
vertices) is not implemented: the benchmark's target meshes are about three
times coarser than the source meshes, so source edges rarely need to stretch
over several target edges; see briefing/method.md.

Batch interface (used by matchers/*.sh):
    python method/geco_lp.py --input-dir IN --output-dir OUT [--uncoupled]
reads every IN/*.npz and writes OUT/<stem>.json with a "vertex_map".
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import traceback
from pathlib import Path

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import csr_matrix
from scipy.spatial.distance import cdist

INPUT_KEYS = (
    "source_vertices",
    "source_faces",
    "source_descriptors",
    "target_vertices",
    "target_faces",
    "target_descriptors",
)


def load_inputs(path: Path) -> dict:
    with np.load(path, allow_pickle=False) as z:
        return {k: np.asarray(z[k]) for k in INPUT_KEYS}


def feature_cost(desc_x: np.ndarray, desc_y: np.ndarray) -> np.ndarray:
    """Per vertex-pair feature difference (n_x, n_y)."""
    return cdist(desc_x, desc_y)


def _half_edges(faces: np.ndarray, n_vertices: int):
    tail = faces.reshape(-1).astype(np.int64)
    head = faces[:, [1, 2, 0]].reshape(-1).astype(np.int64)
    n_faces = len(faces)
    face_of = np.repeat(np.arange(n_faces), 3)
    slot_tail = np.tile(np.array([0, 1, 2]), n_faces)
    slot_head = np.tile(np.array([1, 2, 0]), n_faces)
    lookup = {int(k): i for i, k in enumerate(tail * n_vertices + head)}
    opp = np.array(
        [lookup.get(int(h * n_vertices + t), -1) for t, h in zip(tail, head)], dtype=np.int64
    )
    return tail, head, face_of, slot_tail, slot_head, opp


def _target_extended_edges(faces: np.ndarray, n_vertices: int):
    tail = np.concatenate([faces.reshape(-1), np.arange(n_vertices)])
    head = np.concatenate([faces[:, [1, 2, 0]].reshape(-1), np.arange(n_vertices)])
    pairs = np.unique(np.stack([tail, head], axis=1).astype(np.int64), axis=0)
    tail, head = pairs[:, 0], pairs[:, 1]
    lookup = {int(k): i for i, k in enumerate(tail * n_vertices + head)}
    opp = np.array(
        [lookup.get(int(h * n_vertices + t), -1) for t, h in zip(tail, head)], dtype=np.int64
    )
    return tail, head, opp


def build_lp(inputs: dict, cost: np.ndarray, coupled: bool = True) -> dict:
    """Assemble the (coupling-resolved) GeCo3D LP.

    Returns a dict with c, A (csr), b and the column bookkeeping needed to
    decode a solution (col_h: source half-edge, col_t: target extended edge,
    col_mult: number of original product edges merged into the column).
    """
    fx = np.asarray(inputs["source_faces"], dtype=np.int64)
    fy = np.asarray(inputs["target_faces"], dtype=np.int64)
    nx = len(inputs["source_vertices"])
    ny = len(inputs["target_vertices"])

    s_tail, s_head, face_of, slot_tail, slot_head, s_opp = _half_edges(fx, nx)
    t_tail, t_head, t_opp = _target_extended_edges(fy, ny)
    n_half = len(s_tail)
    n_t = len(t_tail)

    if coupled:
        canonical = np.where((s_opp < 0) | (np.arange(n_half) < s_opp))[0]
    else:
        canonical = np.arange(n_half)
    interior = (s_opp[canonical] >= 0) if coupled else np.zeros(len(canonical), dtype=bool)

    col_h = np.repeat(canonical, n_t)
    col_t = np.tile(np.arange(n_t), len(canonical))
    col_int = np.repeat(interior, n_t)
    # a coupled source edge can only use target edges whose reverse exists
    valid = ~col_int | (t_opp[col_t] >= 0)
    col_h, col_t, col_int = col_h[valid], col_t[valid], col_int[valid]
    n_col = len(col_h)
    inj_of = -np.ones(n_half, dtype=np.int64)
    inj_of[canonical] = np.arange(len(canonical))
    col_inj = inj_of[col_h]

    n_flow = 3 * len(fx) * ny

    def flow_row(face, slot, y):
        return (face * 3 + slot) * ny + y

    cols = np.arange(n_col)
    rows_list = [
        flow_row(face_of[col_h], slot_tail[col_h], t_tail[col_t]),
        flow_row(face_of[col_h], slot_head[col_h], t_head[col_t]),
        n_flow + col_inj,
    ]
    cols_list = [cols, cols, cols]
    vals_list = [-np.ones(n_col), np.ones(n_col), np.ones(n_col)]
    if coupled and np.any(col_int):
        ci = cols[col_int]
        h2 = s_opp[col_h[col_int]]
        t2 = t_opp[col_t[col_int]]
        rows_list += [
            flow_row(face_of[h2], slot_tail[h2], t_tail[t2]),
            flow_row(face_of[h2], slot_head[h2], t_head[t2]),
        ]
        cols_list += [ci, ci]
        vals_list += [-np.ones(len(ci)), np.ones(len(ci))]

    rows = np.concatenate(rows_list)
    cols_all = np.concatenate(cols_list)
    vals = np.concatenate(vals_list)
    n_rows = n_flow + len(canonical)
    a = csr_matrix((vals, (rows, cols_all)), shape=(n_rows, n_col))
    b = np.concatenate([np.zeros(n_flow), np.ones(len(canonical))])

    unit = 0.5 * (cost[s_tail[col_h], t_tail[col_t]] + cost[s_head[col_h], t_head[col_t]])
    col_mult = np.where(col_int, 2.0, 1.0)
    c = unit * col_mult

    return dict(
        c=c,
        A=a,
        b=b,
        col_h=col_h,
        col_t=col_t,
        col_mult=col_mult,
        s_tail=s_tail,
        s_head=s_head,
        t_tail=t_tail,
        t_head=t_head,
        s_opp=s_opp,
        t_opp=t_opp,
        n_source=nx,
        n_target=ny,
    )


# HiGHS interior point (with crossover): deterministic and 2.5-4x faster than
# dual simplex on these LPs. No time limit is set anywhere.
LP_METHOD = "highs-ipm"


def solve_lp(lp: dict, method: str | None = None, options: dict | None = None) -> tuple[np.ndarray, dict]:
    res = linprog(
        lp["c"],
        A_ub=lp.get("A_ub"),
        b_ub=lp.get("b_ub"),
        A_eq=lp["A"],
        b_eq=lp["b"],
        bounds=(0.0, None),
        method=method or LP_METHOD,
        options=options or {},
    )
    if res.x is None:
        raise RuntimeError(f"LP failed: {res.message}")
    x = np.clip(np.asarray(res.x, dtype=float), 0.0, 1.0)
    info = dict(
        status=str(res.message),
        objective=float(res.fun),
        num_columns=int(len(x)),
        num_rows=int(lp["A"].shape[0]),
        max_fractionality=float(np.max(np.minimum(x, 1.0 - x))) if len(x) else 0.0,
    )
    return x, info


def decode_vertex_map(lp: dict, x: np.ndarray) -> np.ndarray:
    votes = np.zeros((lp["n_source"], lp["n_target"]))
    w = x * lp["col_mult"]
    keep = w > 1e-9
    h, t, w = lp["col_h"][keep], lp["col_t"][keep], w[keep]
    np.add.at(votes, (lp["s_tail"][h], lp["t_tail"][t]), w)
    np.add.at(votes, (lp["s_head"][h], lp["t_head"][t]), w)
    return votes.argmax(axis=1).astype(np.int64)


def match(inputs: dict, coupled: bool = True, cost: np.ndarray | None = None) -> dict:
    if cost is None:
        cost = feature_cost(inputs["source_descriptors"], inputs["target_descriptors"])
    t0 = time.time()
    lp = build_lp(inputs, cost, coupled=coupled)
    x, info = solve_lp(lp)
    vertex_map = decode_vertex_map(lp, x)
    info["seconds"] = round(time.time() - t0, 3)
    return {"vertex_map": vertex_map.tolist(), "diagnostics": info}


def run_batch(input_dir: Path, output_dir: Path, coupled: bool, name: str) -> int:
    output_dir.mkdir(parents=True, exist_ok=True)
    n_fail = 0
    for path in sorted(input_dir.glob("*.npz")):
        try:
            result = match(load_inputs(path), coupled=coupled)
            result["method"] = name
            (output_dir / f"{path.stem}.json").write_text(json.dumps(result) + "\n")
            d = result["diagnostics"]
            print(
                f"[{name}] {path.stem}: cols={d['num_columns']} "
                f"frac={d['max_fractionality']:.3g} {d['seconds']}s",
                flush=True,
            )
        except Exception:
            n_fail += 1
            print(f"[{name}] {path.stem}: FAILED", file=sys.stderr, flush=True)
            traceback.print_exc()
    return n_fail


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input-dir", required=True)
    ap.add_argument("--output-dir", required=True)
    ap.add_argument("--uncoupled", action="store_true", help="ablation: drop L x = 0")
    args = ap.parse_args()
    name = "uncoupled_cycle_lp" if args.uncoupled else "geco3d_coupled_lp"
    run_batch(Path(args.input_dir), Path(args.output_dir), coupled=not args.uncoupled, name=name)


if __name__ == "__main__":
    main()
