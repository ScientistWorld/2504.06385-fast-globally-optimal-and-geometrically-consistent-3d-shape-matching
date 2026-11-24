"""Descriptor nearest-neighbour baseline: each source vertex takes the target
vertex with the closest descriptor (no use of mesh connectivity).

Batch interface (used by matchers/nearest_feature.sh):
    python baseline/nearest_feature.py --input-dir IN --output-dir OUT
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.spatial.distance import cdist


def match(source_descriptors: np.ndarray, target_descriptors: np.ndarray) -> np.ndarray:
    return cdist(source_descriptors, target_descriptors).argmin(axis=1).astype(np.int64)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input-dir", required=True)
    ap.add_argument("--output-dir", required=True)
    args = ap.parse_args()
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    for path in sorted(Path(args.input_dir).glob("*.npz")):
        with np.load(path, allow_pickle=False) as z:
            vm = match(z["source_descriptors"], z["target_descriptors"])
        (out / f"{path.stem}.json").write_text(
            json.dumps({"method": "nearest_feature", "vertex_map": vm.tolist()}) + "\n"
        )


if __name__ == "__main__":
    main()
