#!/bin/bash
# Run the paper's method (GeCo3D coupled product-graph LP) on the visible
# training pairs; maps are written to outputs/train/geco3d_coupled_lp/<exp>/.
# Scoring always goes through the evaluators, which call matchers/*.sh.

set -e

cd /home/user
export PYTHONPATH=/home/user:${PYTHONPATH:-}

for exp in full_shape_matching noisy_descriptor_matching partial_to_full_matching; do
  bash matchers/geco3d_coupled_lp.sh "/home/user/data/train/${exp}" "/home/user/outputs/train/geco3d_coupled_lp/${exp}"
done
bash scripts/evaluate.sh
