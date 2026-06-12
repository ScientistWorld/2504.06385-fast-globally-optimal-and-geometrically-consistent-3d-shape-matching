#!/bin/bash
# Run the paper's proposed method.
#
# This script trains/runs the paper's method using code in method/.
#
# Usage:
#   bash scripts/method.sh

set -e

cd /home/user
export PYTHONPATH=/home/user:${PYTHONPATH:-}

mkdir -p outputs

for spec in \
  "synthetic_full_shape_matching:data/synthetic_grid_pair.npz" \
  "synthetic_twist_shape_matching:data/synthetic_twist_pair.npz"
do
  experiment="${spec%%:*}"
  data_path="${spec#*:}"
  out_dir="outputs/${experiment}"
  mkdir -p "${out_dir}"
  python method/geco_lp.py --data "${data_path}" --output "${out_dir}/geco3d_coupled_lp.json"
  python method/geco_lp.py --data "${data_path}" --output "${out_dir}/uncoupled_cycle_lp.json" --uncoupled
done

bash scripts/evaluate.sh
