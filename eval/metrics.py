"""Method-agnostic evaluation for shape-matching artifacts."""

from __future__ import annotations

from pathlib import Path
import argparse
import json

import numpy as np

from data.synthetic_mesh import (
    ensure_default_dataset,
    graph_distances,
    load_pair,
    mesh_area,
    undirected_edges,
)


def _consistency_rate(mapping: np.ndarray, target_faces: np.ndarray, source_faces: np.ndarray) -> float:
    target_adj = {tuple(sorted(e)) for e in undirected_edges(target_faces)}
    ok = 0
    total = 0
    for u, v in undirected_edges(source_faces):
        mu, mv = int(mapping[u]), int(mapping[v])
        total += 1
        if mu == mv or tuple(sorted((mu, mv))) in target_adj:
            ok += 1
    return ok / total if total else 1.0


def _dirichlet_energy(
    mapping: np.ndarray,
    source_vertices: np.ndarray,
    source_faces: np.ndarray,
    target_vertices: np.ndarray,
) -> float:
    vals = []
    for u, v in undirected_edges(source_faces):
        src_len2 = float(np.sum((source_vertices[u] - source_vertices[v]) ** 2))
        tgt_len2 = float(np.sum((target_vertices[mapping[u]] - target_vertices[mapping[v]]) ** 2))
        vals.append(tgt_len2 / max(src_len2, 1e-12))
    return float(np.mean(vals))


def evaluate_artifact(path: Path, pair_path: str) -> tuple[str, dict]:
    pair = load_pair(pair_path)
    artifact = json.loads(path.read_text())
    mapping = np.asarray(artifact["vertex_map"], dtype=int)
    dist = graph_distances(pair.target_vertices, pair.target_faces)
    norm = np.sqrt(mesh_area(pair.target_vertices, pair.target_faces))
    gt = pair.gt_map
    geodesic = dist[mapping, gt] / max(norm, 1e-12)
    exact = mapping == gt
    metrics = {
        "mean_geodesic_error": float(np.mean(geodesic)),
        "exact_vertex_accuracy": float(np.mean(exact)),
        "geometric_consistency_rate": float(
            _consistency_rate(mapping, pair.target_faces, pair.source_faces)
        ),
        "dirichlet_energy": _dirichlet_energy(
            mapping, pair.source_vertices, pair.source_faces, pair.target_vertices
        ),
    }
    if "max_fractionality" in artifact:
        metrics["max_fractionality"] = float(artifact["max_fractionality"])
    if "num_variables" in artifact:
        metrics["num_variables"] = int(artifact["num_variables"])
    return str(artifact.get("method", path.stem)), metrics


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="data/synthetic_grid_pair.npz")
    parser.add_argument("--outputs", default="outputs")
    parser.add_argument("--scores", default="scoring/scores.json")
    args = parser.parse_args()
    ensure_default_dataset(args.data)
    out_dir = Path(args.outputs)
    results = {}
    for artifact in sorted(out_dir.glob("*.json")):
        name, metrics = evaluate_artifact(artifact, args.data)
        results[name] = metrics
    if not results:
        raise SystemExit(f"No JSON artifacts found in {out_dir}")
    scores = {
        "experiments": {
            "synthetic_full_shape_matching": {
                "results": results,
            }
        }
    }
    score_path = Path(args.scores)
    score_path.parent.mkdir(parents=True, exist_ok=True)
    score_path.write_text(json.dumps(scores, indent=2) + "\n")


if __name__ == "__main__":
    main()
