#!/bin/bash
# Run the baselines (descriptor nearest neighbour; uncoupled cycle LP
# ablation) on the visible training pairs; maps go to outputs/train/<name>/.

set -e

cd /home/user
export PYTHONPATH=/home/user:${PYTHONPATH:-}

for exp in full_shape_matching noisy_descriptor_matching partial_to_full_matching; do
  for m in nearest_feature uncoupled_cycle_lp; do
    bash "matchers/${m}.sh" "/home/user/data/train/${exp}" "/home/user/outputs/train/${m}/${exp}"
  done
done
bash scripts/evaluate.sh
