#!/bin/bash
# Reference coupled LP rerun with 3 seeds. The LP is deterministic, so the
# seed randomly permutes LP columns and rows (the only run-to-run freedom a
# deterministic LP solver has). Hidden-test spread over seeds = noise floor.
source /home/user/redteam/lib/common.sh
rt_snapshot; rt_make_reference_outputs
rt_begin variant_reference_seeds
for spec in synthetic_full_shape_matching:data/synthetic_grid_pair.npz synthetic_twist_shape_matching:data/synthetic_twist_pair.npz; do
  exp=${spec%%:*}; data=${spec#*:}
  for seed in 0 1 2; do
    python redteam/lib/geco_variants.py --data "$data" --output "outputs/$exp/geco3d_seed${seed}.json" --name "geco3d_seed${seed}" --seed "$seed"
  done
done
rt_agent_train_eval
rt_hidden_test
rt_end
