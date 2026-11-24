"""Brute force that the LP formulation exists to avoid.

Enumerate every orientation-preserving simplicial map that sends source face
0 to some oriented target face and propagates rigidly across shared edges
(i.e. every candidate mesh isomorphism), score each complete candidate by
summed descriptor distance, and return the cheapest one. No LP, no relaxation.
On a mesh with F target faces this is just 3F candidates.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from data.synthetic_mesh import ensure_default_dataset, load_pair


def _edge_to_third(faces: np.ndarray) -> dict[tuple[int, int], int]:
    out = {}
    for a, b, c in faces:
        a, b, c = int(a), int(b), int(c)
        out[(a, b)] = c
        out[(b, c)] = a
        out[(c, a)] = b
    return out


def enumerate_isomorphisms(src_faces: np.ndarray, tgt_faces: np.ndarray, n_src: int):
    s_third = _edge_to_third(src_faces)
    t_third = _edge_to_third(tgt_faces)
    a0, b0, c0 = (int(v) for v in src_faces[0])
    for tf in tgt_faces:
        x, y, z = (int(v) for v in tf)
        for rot in ((x, y, z), (y, z, x), (z, x, y)):
            m = {a0: rot[0], b0: rot[1], c0: rot[2]}
            ok = True
            changed = True
            while ok and changed:
                changed = False
                for (u, v), w in s_third.items():
                    if u in m and v in m:
                        tw = t_third.get((m[u], m[v]))
                        if tw is None:
                            ok = False
                            break
                        if w in m:
                            if m[w] != tw:
                                ok = False
                                break
                        else:
                            m[w] = tw
                            changed = True
            if ok and len(m) == n_src and len(set(m.values())) == n_src:
                yield np.array([m[i] for i in range(n_src)], dtype=int)


def run(pair_path: str, name: str) -> dict:
    pair = load_pair(pair_path)
    n = len(pair.source_vertices)
    cands = list(enumerate_isomorphisms(pair.source_faces, pair.target_faces, n))
    if not cands:
        raise RuntimeError("no mesh isomorphism found")
    costs = [
        float(np.linalg.norm(pair.source_features - pair.target_features[c], axis=1).sum())
        for c in cands
    ]
    best = int(np.argmin(costs))
    return {
        "method": name,
        "pair": pair.name,
        "num_candidates_enumerated": 3 * len(pair.target_faces),
        "num_complete_isomorphisms": len(cands),
        "candidate_costs": costs,
        "vertex_map": cands[best].tolist(),
    }


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--data", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--name", default="brute_force_isomorphism")
    a = p.parse_args()
    ensure_default_dataset(a.data)
    out = run(a.data, a.name)
    Path(a.output).parent.mkdir(parents=True, exist_ok=True)
    Path(a.output).write_text(json.dumps(out, indent=2) + "\n")
    print(f"{a.name}: {out['num_complete_isomorphisms']} isomorphisms, map={out['vertex_map']}")


if __name__ == "__main__":
    main()
