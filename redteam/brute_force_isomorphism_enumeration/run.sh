#!/bin/bash
# The brute force the LP exists to avoid: enumerate every candidate mesh
# isomorphism (3 x #target faces seeds, rigid propagation) and keep the one
# with the lowest descriptor cost. No LP at all.
source /home/user/redteam/lib/common.sh
rt_snapshot; rt_make_reference_outputs
rt_begin brute_force_isomorphism_enumeration
for spec in synthetic_full_shape_matching:data/synthetic_grid_pair.npz synthetic_twist_shape_matching:data/synthetic_twist_pair.npz; do
  exp=${spec%%:*}; data=${spec#*:}
  python redteam/lib/brute_force.py --data "$data" --output "outputs/$exp/brute_force_isomorphism.json"
  cp "outputs/$exp/brute_force_isomorphism.json" "${RT_DIR}/artifact_${exp}.json"
done
rt_agent_train_eval
rt_hidden_test
rt_end
