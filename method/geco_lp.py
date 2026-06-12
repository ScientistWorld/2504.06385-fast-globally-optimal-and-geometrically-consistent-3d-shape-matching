"""GeCo3D LP relaxation for small triangular meshes.

This implements the paper's computational core at benchmark scale:
each source triangle is a surface cycle, product graph variables match source
cycle edges to directed target edges or target self-edges, and the LP enforces
flow conservation, per-source-edge injectivity, and opposite-edge coupling.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import argparse
import json
from typing import Dict, List, Tuple

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix, vstack

from data.synthetic_mesh import directed_edges_from_faces, ensure_default_dataset, load_pair


@dataclass(frozen=True)
class LPIndex:
    face_id: int
    local_edge: int
    src_u: int
    src_v: int
    tgt_u: int
    tgt_v: int


def _target_extended_edges(faces: np.ndarray, n_vertices: int) -> list[tuple[int, int]]:
    edges = list(dict.fromkeys(directed_edges_from_faces(faces)))
    edges.extend((i, i) for i in range(n_vertices))
    return edges


def _opposite_target_index(edges: list[tuple[int, int]]) -> dict[int, int | None]:
    lookup = {e: i for i, e in enumerate(edges)}
    out = {}
    for i, (u, v) in enumerate(edges):
        if u == v:
            out[i] = lookup[(u, u)]
        else:
            out[i] = lookup.get((v, u))
    return out


def _build_variables(
    source_faces: np.ndarray, target_edges: list[tuple[int, int]]
) -> tuple[list[LPIndex], dict[tuple[int, int, int], int]]:
    variables: list[LPIndex] = []
    by_face_edge_target: dict[tuple[int, int, int], int] = {}
    for fid, (a, b, c) in enumerate(source_faces):
        for le, (u, v) in enumerate(((a, b), (b, c), (c, a))):
            for teid, (tu, tv) in enumerate(target_edges):
                idx = len(variables)
                variables.append(LPIndex(fid, le, int(u), int(v), int(tu), int(tv)))
                by_face_edge_target[(fid, le, teid)] = idx
    return variables, by_face_edge_target


def _source_occurrences(source_faces: np.ndarray) -> dict[tuple[int, int], tuple[int, int]]:
    occ = {}
    for fid, (a, b, c) in enumerate(source_faces):
        for le, edge in enumerate(((a, b), (b, c), (c, a))):
            occ[(int(edge[0]), int(edge[1]))] = (fid, le)
    return occ


def _flow_constraints(
    variables: list[LPIndex],
    source_faces: np.ndarray,
    n_target_vertices: int,
) -> coo_matrix:
    rows: list[int] = []
    cols: list[int] = []
    vals: list[float] = []
    row_lookup = {}
    row = 0
    for fid, face in enumerate(source_faces):
        for sx in face:
            for ty in range(n_target_vertices):
                row_lookup[(fid, int(sx), ty)] = row
                row += 1
    for col, var in enumerate(variables):
        rows.append(row_lookup[(var.face_id, var.src_v, var.tgt_v)])
        cols.append(col)
        vals.append(1.0)
        rows.append(row_lookup[(var.face_id, var.src_u, var.tgt_u)])
        cols.append(col)
        vals.append(-1.0)
    return coo_matrix((vals, (rows, cols)), shape=(row, len(variables)))


def _injectivity_constraints(
    variables: list[LPIndex], source_faces: np.ndarray
) -> tuple[coo_matrix, np.ndarray]:
    rows: list[int] = []
    cols: list[int] = []
    vals: list[float] = []
    row_lookup = {}
    row = 0
    for fid, face in enumerate(source_faces):
        for le in range(3):
            row_lookup[(fid, le)] = row
            row += 1
    for col, var in enumerate(variables):
        rows.append(row_lookup[(var.face_id, var.local_edge)])
        cols.append(col)
        vals.append(1.0)
    return coo_matrix((vals, (rows, cols)), shape=(row, len(variables))), np.ones(row)


def _coupling_constraints(
    source_faces: np.ndarray,
    target_edges: list[tuple[int, int]],
    by_face_edge_target: dict[tuple[int, int, int], int],
) -> coo_matrix:
    occ = _source_occurrences(source_faces)
    opp_tgt = _opposite_target_index(target_edges)
    rows: list[int] = []
    cols: list[int] = []
    vals: list[float] = []
    row = 0
    seen: set[tuple[int, int]] = set()
    for (u, v), (fid, le) in occ.items():
        if (v, u) not in occ or tuple(sorted((u, v))) in seen:
            continue
        seen.add(tuple(sorted((u, v))))
        ofid, ole = occ[(v, u)]
        for teid in range(len(target_edges)):
            opposite_teid = opp_tgt[teid]
            if opposite_teid is None:
                # A coupled interior source edge cannot be glued to a target
                # boundary edge that lacks the reverse directed edge.
                cols.append(by_face_edge_target[(fid, le, teid)])
                rows.append(row)
                vals.append(1.0)
                row += 1
                cols.append(by_face_edge_target[(ofid, ole, teid)])
                rows.append(row)
                vals.append(1.0)
                row += 1
                continue
            cols.append(by_face_edge_target[(fid, le, teid)])
            rows.append(row)
            vals.append(1.0)
            cols.append(by_face_edge_target[(ofid, ole, opposite_teid)])
            rows.append(row)
            vals.append(-1.0)
            row += 1
    return coo_matrix((vals, (rows, cols)), shape=(row, len(by_face_edge_target)))


def build_and_solve(pair_path: str, coupled: bool = True) -> dict:
    pair = load_pair(pair_path)
    target_edges = _target_extended_edges(pair.target_faces, len(pair.target_vertices))
    variables, by_face_edge_target = _build_variables(pair.source_faces, target_edges)

    costs = np.zeros(len(variables), dtype=float)
    for i, var in enumerate(variables):
        endpoint_cost = (
            np.linalg.norm(pair.source_features[var.src_u] - pair.target_features[var.tgt_u])
            + np.linalg.norm(pair.source_features[var.src_v] - pair.target_features[var.tgt_v])
        )
        src_len = np.linalg.norm(pair.source_vertices[var.src_u] - pair.source_vertices[var.src_v])
        tgt_len = np.linalg.norm(pair.target_vertices[var.tgt_u] - pair.target_vertices[var.tgt_v])
        costs[i] = endpoint_cost + 0.25 * abs(src_len - tgt_len)

    flow = _flow_constraints(variables, pair.source_faces, len(pair.target_vertices))
    inject, b_inject = _injectivity_constraints(variables, pair.source_faces)
    matrices = [flow, inject]
    rhs = [np.zeros(flow.shape[0]), b_inject]
    if coupled:
        coupling = _coupling_constraints(pair.source_faces, target_edges, by_face_edge_target)
        matrices.append(coupling)
        rhs.append(np.zeros(coupling.shape[0]))
    a_eq = vstack(matrices).tocsr()
    b_eq = np.concatenate(rhs)

    res = linprog(
        costs,
        A_eq=a_eq,
        b_eq=b_eq,
        bounds=(0.0, 1.0),
        method="highs",
        options={"presolve": True},
    )
    if not res.success:
        raise RuntimeError(f"LP failed: {res.message}")

    x = np.asarray(res.x)
    max_fractionality = float(np.max(np.minimum(x, 1.0 - x)))
    if coupled and max_fractionality > 1e-6:
        raise RuntimeError(
            "Coupled GeCo3D LP relaxation is fractional; refusing to decode "
            f"as a globally consistent matching (max fractionality={max_fractionality:.3g})."
        )

    votes = np.zeros((len(pair.source_vertices), len(pair.target_vertices)), dtype=float)
    selected_targets = [set() for _ in range(len(pair.source_vertices))]
    edge_assignments = []
    for val, var in zip(x, variables):
        if val <= 1e-7:
            continue
        votes[var.src_u, var.tgt_u] += val
        votes[var.src_v, var.tgt_v] += val
        if val > 1.0 - 1e-6:
            selected_targets[var.src_u].add(var.tgt_u)
            selected_targets[var.src_v].add(var.tgt_v)
        edge_assignments.append(
            {
                "weight": float(val),
                "source_edge": [var.src_u, var.src_v],
                "target_edge": [var.tgt_u, var.tgt_v],
                "face": var.face_id,
                "local_edge": var.local_edge,
            }
        )
    vertex_vote_conflicts = int(sum(len(targets) > 1 for targets in selected_targets))
    if coupled and vertex_vote_conflicts:
        raise RuntimeError(
            "Coupled GeCo3D LP selected inconsistent target vertices for "
            f"{vertex_vote_conflicts} source vertices."
        )
    vertex_map = votes.argmax(axis=1).astype(int)
    return {
        "method": "geco3d_coupled_lp" if coupled else "uncoupled_cycle_lp",
        "pair": pair.name,
        "status": res.message,
        "objective": float(res.fun),
        "num_variables": int(len(variables)),
        "num_constraints": int(a_eq.shape[0]),
        "max_fractionality": max_fractionality,
        "is_integral": bool(max_fractionality <= 1e-6),
        "vertex_vote_conflicts": vertex_vote_conflicts,
        "vertex_map": vertex_map.tolist(),
        "edge_assignments": edge_assignments,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="data/synthetic_grid_pair.npz")
    parser.add_argument("--output", default="outputs/geco3d.json")
    parser.add_argument("--uncoupled", action="store_true")
    args = parser.parse_args()
    ensure_default_dataset(args.data)
    result = build_and_solve(args.data, coupled=not args.uncoupled)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
