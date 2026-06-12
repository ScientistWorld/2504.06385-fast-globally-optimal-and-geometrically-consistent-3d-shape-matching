"""Held-out test-slice evaluator for synthetic shape-matching artifacts."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from data.synthetic_mesh import (
    ensure_default_dataset,
    graph_distances,
    load_pair,
    mesh_area,
    undirected_edges,
)


DEFAULT_EXPERIMENTS = {
    "synthetic_full_shape_matching": (
        "data/synthetic_grid_pair.npz",
        "outputs/synthetic_full_shape_matching",
    ),
    "synthetic_twist_shape_matching": (
        "data/synthetic_twist_pair.npz",
        "outputs/synthetic_twist_shape_matching",
    ),
}


def test_vertex_mask(source_vertices: np.ndarray) -> np.ndarray:
    """Use the upper half of source vertices as the held-out test slice."""
    median_y = float(np.median(source_vertices[:, 1]))
    return source_vertices[:, 1] > median_y


def consistency_rate(
    mapping: np.ndarray,
    target_faces: np.ndarray,
    source_faces: np.ndarray,
    source_mask: np.ndarray,
) -> float:
    target_adj = {tuple(sorted(e)) for e in undirected_edges(target_faces)}
    ok = 0
    total = 0
    for u, v in undirected_edges(source_faces):
        if not (source_mask[u] and source_mask[v]):
            continue
        mu, mv = int(mapping[u]), int(mapping[v])
        total += 1
        if mu == mv or tuple(sorted((mu, mv))) in target_adj:
            ok += 1
    return ok / total if total else 1.0


def unique_target_fraction(mapping: np.ndarray, source_mask: np.ndarray) -> float:
    selected = mapping[source_mask]
    if selected.size == 0:
        return 1.0
    return float(np.unique(selected).size / selected.size)


def face_orientation_consistency_rate(
    mapping: np.ndarray,
    target_faces: np.ndarray,
    source_faces: np.ndarray,
    source_mask: np.ndarray,
) -> float:
    oriented_faces: set[tuple[int, int, int]] = set()
    for a, b, c in target_faces:
        face = (int(a), int(b), int(c))
        oriented_faces.update(
            {
                face,
                (face[1], face[2], face[0]),
                (face[2], face[0], face[1]),
            }
        )

    ok = 0
    total = 0
    for a, b, c in source_faces:
        if not (source_mask[a] and source_mask[b] and source_mask[c]):
            continue
        total += 1
        mapped_face = (int(mapping[a]), int(mapping[b]), int(mapping[c]))
        if mapped_face in oriented_faces:
            ok += 1
    return ok / total if total else 1.0


def dirichlet_energy(
    mapping: np.ndarray,
    source_vertices: np.ndarray,
    source_faces: np.ndarray,
    target_vertices: np.ndarray,
    source_mask: np.ndarray,
) -> float:
    vals = []
    for u, v in undirected_edges(source_faces):
        if not (source_mask[u] and source_mask[v]):
            continue
        src_len2 = float(np.sum((source_vertices[u] - source_vertices[v]) ** 2))
        tgt_len2 = float(np.sum((target_vertices[mapping[u]] - target_vertices[mapping[v]]) ** 2))
        vals.append(tgt_len2 / max(src_len2, 1e-12))
    return float(np.mean(vals)) if vals else 0.0


def expected_methods_by_experiment(path: Path) -> dict[str, set[str]] | None:
    if not path.exists():
        return None
    scores = json.loads(path.read_text())
    experiments = scores.get("experiments", scores)
    expected: dict[str, set[str]] = {}
    for exp_name, exp_data in experiments.items():
        if exp_name.startswith("_") or not isinstance(exp_data, dict):
            continue
        methods = exp_data.get("results", exp_data)
        if isinstance(methods, dict):
            expected[exp_name] = {
                name for name in methods.keys() if not str(name).startswith("_")
            }
    return expected


def evaluate_artifact(path: Path, pair_path: str) -> tuple[str, dict[str, float | int]]:
    pair = load_pair(pair_path)
    artifact = json.loads(path.read_text())
    mapping = np.asarray(artifact["vertex_map"], dtype=int)
    if mapping.shape != pair.gt_map.shape:
        raise ValueError(
            f"{path}: vertex_map length {mapping.size} does not match "
            f"dataset length {pair.gt_map.size}"
        )

    source_mask = test_vertex_mask(pair.source_vertices)
    dist = graph_distances(pair.target_vertices, pair.target_faces)
    norm = np.sqrt(mesh_area(pair.target_vertices, pair.target_faces))
    gt = pair.gt_map
    geodesic = dist[mapping[source_mask], gt[source_mask]] / max(norm, 1e-12)
    exact = mapping[source_mask] == gt[source_mask]
    metrics: dict[str, float | int] = {
        "mean_geodesic_error": float(np.mean(geodesic)),
        "exact_vertex_accuracy": float(np.mean(exact)),
        "geometric_consistency_rate": float(
            consistency_rate(mapping, pair.target_faces, pair.source_faces, source_mask)
        ),
        "face_orientation_consistency_rate": float(
            face_orientation_consistency_rate(
                mapping, pair.target_faces, pair.source_faces, source_mask
            )
        ),
        "unique_target_fraction": unique_target_fraction(mapping, source_mask),
        "dirichlet_energy": dirichlet_energy(
            mapping,
            pair.source_vertices,
            pair.source_faces,
            pair.target_vertices,
            source_mask,
        ),
    }
    if "max_fractionality" in artifact:
        metrics["max_fractionality"] = float(artifact["max_fractionality"])
    if "num_variables" in artifact:
        metrics["num_variables"] = int(artifact["num_variables"])
    return str(artifact.get("method", path.stem)), metrics


def evaluate_output_dir(
    out_dir: Path,
    pair_path: str,
    required_methods: set[str] | None,
) -> dict[str, dict[str, float | int]]:
    if not out_dir.exists():
        if required_methods:
            raise FileNotFoundError(f"Missing output directory {out_dir}")
        return {}

    results: dict[str, dict[str, float | int]] = {}
    for artifact in sorted(out_dir.glob("*.json")):
        name, metrics = evaluate_artifact(artifact, pair_path)
        if required_methods is not None and name not in required_methods:
            continue
        if name in results:
            raise ValueError(f"Duplicate method name '{name}' in {out_dir}")
        results[name] = metrics

    if required_methods is not None:
        missing = sorted(required_methods - set(results))
        if missing:
            raise FileNotFoundError(
                f"{out_dir} is missing JSON artifacts for train-scored methods: {missing}"
            )
    return results


def build_scores(outputs: Path, data_path: str, methods_from: Path) -> dict:
    required = expected_methods_by_experiment(methods_from)
    experiments = {}
    for exp_name, (pair_path, out_dir_name) in DEFAULT_EXPERIMENTS.items():
        if required is not None and exp_name not in required:
            continue
        ensure_default_dataset(pair_path)
        results = evaluate_output_dir(
            Path(out_dir_name),
            pair_path,
            None if required is None else required.get(exp_name, set()),
        )
        if results:
            experiments[exp_name] = {"results": results}

    if not experiments and required is None:
        ensure_default_dataset(data_path)
        results = evaluate_output_dir(outputs, data_path, None)
        if not results:
            raise SystemExit(f"No JSON artifacts found in {outputs}")
        experiments["synthetic_full_shape_matching"] = {"results": results}

    if required is not None:
        missing_exps = sorted(set(required) - set(experiments))
        if missing_exps:
            raise FileNotFoundError(
                f"Missing held-out scores for train-scored experiments: {missing_exps}"
            )

    return {"_slice": "test", "experiments": experiments}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("method_and_run_name", nargs="?")
    parser.add_argument("checkpoint", nargs="?")
    parser.add_argument("--data", default="data/synthetic_grid_pair.npz")
    parser.add_argument("--outputs", default="outputs")
    parser.add_argument("--scores", default="scoring/scores_test.json")
    parser.add_argument("--methods-from", default="scoring/scores_train.json")
    args = parser.parse_args()

    scores = build_scores(Path(args.outputs), args.data, Path(args.methods_from))
    score_path = Path(args.scores)
    score_path.parent.mkdir(parents=True, exist_ok=True)
    score_path.write_text(json.dumps(scores, indent=2) + "\n")


if __name__ == "__main__":
    main()
