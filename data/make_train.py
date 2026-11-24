"""Write the visible training pairs to data/train/<experiment>/pair_XX.npz.

Idempotent: existing files are left untouched unless --force is given.
Each file holds the matcher inputs plus the ground truth (gt_map,
gt_positions). Matchers never receive the gt_* arrays: the evaluator hands
them an inputs-only copy.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from data.shapegen import EXPERIMENTS, make_pair

N_TRAIN_PAIRS = 6
TRAIN_SEED_BASE = 10_000


def train_seed(exp_index: int, k: int) -> int:
    return TRAIN_SEED_BASE + 1000 * exp_index + k


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/train")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    root = Path(args.out)
    for ei, (exp, cfg) in enumerate(EXPERIMENTS.items()):
        d = root / exp
        d.mkdir(parents=True, exist_ok=True)
        for k in range(N_TRAIN_PAIRS):
            path = d / f"pair_{k:02d}.npz"
            if path.exists() and not args.force:
                continue
            pair = make_pair(cfg, train_seed(ei, k))
            np.savez(path, **pair)
            print(f"wrote {path} ({len(pair['source_vertices'])} -> {len(pair['target_vertices'])} vertices)")


if __name__ == "__main__":
    main()
