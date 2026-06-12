#!/bin/bash
# Reproduce the paper's results end-to-end.
#
# This script runs inside the compute container and should call
# scripts/baseline.sh and scripts/method.sh to run baselines and
# the paper's method, each of which calls scripts/evaluate.sh.
#
# Assumes:
#   - Container is built (environment/container.sif)
#   - Data and models are downloaded (via scripts/download.sh)
#   - Working directory is /home/user
#
# This is the "gold standard" reproduction — 
# You do not need to run this, but keep this in good shape
# so other agents can easily run a full loop of reproduction and get the paper's numbers.

set -e

cd /home/user
export PYTHONPATH=/home/user:${PYTHONPATH:-}

rm -rf outputs
mkdir -p outputs

for spec in \
  "synthetic_full_shape_matching:data/synthetic_grid_pair.npz" \
  "synthetic_twist_shape_matching:data/synthetic_twist_pair.npz"
do
  experiment="${spec%%:*}"
  data_path="${spec#*:}"
  out_dir="outputs/${experiment}"
  mkdir -p "${out_dir}"
  python -c "from data.synthetic_mesh import ensure_default_dataset; ensure_default_dataset('${data_path}')"
  python baseline/nearest_feature.py --data "${data_path}" --output "${out_dir}/nearest_feature.json"
  python method/geco_lp.py --data "${data_path}" --output "${out_dir}/geco3d_coupled_lp.json"
  python method/geco_lp.py --data "${data_path}" --output "${out_dir}/uncoupled_cycle_lp.json" --uncoupled
done

bash scripts/evaluate.sh
