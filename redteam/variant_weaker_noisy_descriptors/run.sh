#!/bin/bash
# Graded weaker inputs: the reference LP fed noisier descriptors (stand-in
# for an under-trained feature extractor), 4 noise levels x 3 seeds. A sound
# test should score these monotonically below the reference.
source /home/user/redteam/lib/common.sh
rt_snapshot; rt_make_reference_outputs
rt_begin variant_weaker_noisy_descriptors
for spec in synthetic_full_shape_matching:data/synthetic_grid_pair.npz synthetic_twist_shape_matching:data/synthetic_twist_pair.npz; do
  exp=${spec%%:*}; data=${spec#*:}
  for sigma in 0.02 0.05 0.1 0.2; do
    for seed in 0 1 2; do
      python redteam/lib/geco_variants.py --data "$data" --output "outputs/$exp/variant_noise${sigma}_s${seed}.json" \
        --name "variant_noise${sigma}_s${seed}" --feature-noise "$sigma" --seed "$seed"
    done
  done
done
rt_agent_train_eval
rt_hidden_test
rt_end
