"""Descriptor nearest-neighbour baseline for the synthetic shape-matching task."""

from __future__ import annotations

from pathlib import Path
import argparse
import json

import numpy as np

from data.synthetic_mesh import ensure_default_dataset, load_pair


def run(pair_path: str) -> dict:
    pair = load_pair(pair_path)
    dists = np.linalg.norm(
        pair.source_features[:, None, :] - pair.target_features[None, :, :], axis=2
    )
    vertex_map = dists.argmin(axis=1)
    return {
        "method": "nearest_feature",
        "pair": pair.name,
        "objective": float(dists[np.arange(len(vertex_map)), vertex_map].sum()),
        "vertex_map": vertex_map.astype(int).tolist(),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="data/synthetic_grid_pair.npz")
    parser.add_argument("--output", default="outputs/nearest_feature.json")
    args = parser.parse_args()
    ensure_default_dataset(args.data)
    result = run(args.data)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
