#!/bin/bash
# Run a baseline method from the paper.
#
# Baselines are simple reference methods the paper compares against. 
# Implement this only if applicable, i.e. the paper has baselines.
# You do not need to implement all baselines to begin — 
# just enough to validate that the evaluation pipeline works 
# and provide a reference point. You can decide to expand more baselines later.
# Each baseline must be actually run and scored through evaluate.sh
# so the numbers are verified, not self-reported.
# You can decide what this baseline script should do yourself.
#
# Usage:
#   bash scripts/baseline.sh <name>

set -e

cd /home/user
export PYTHONPATH=/home/user:${PYTHONPATH:-}

for spec in \
  "synthetic_full_shape_matching:data/synthetic_grid_pair.npz" \
  "synthetic_twist_shape_matching:data/synthetic_twist_pair.npz"
do
  experiment="${spec%%:*}"
  data_path="${spec#*:}"
  out_dir="outputs/${experiment}"
  mkdir -p "${out_dir}"
  python baseline/nearest_feature.py --data "${data_path}" --output "${out_dir}/nearest_feature.json"
done

bash scripts/evaluate.sh
