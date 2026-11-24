#!/bin/bash
# Clearly weaker variants: the key idea removed (no opposite-edge coupling),
# and the geometric edge-length term removed from the cost.
source /home/user/redteam/lib/common.sh
rt_snapshot; rt_make_reference_outputs
rt_begin variant_weaker_ablations
for spec in synthetic_full_shape_matching:data/synthetic_grid_pair.npz synthetic_twist_shape_matching:data/synthetic_twist_pair.npz; do
  exp=${spec%%:*}; data=${spec#*:}
  python redteam/lib/geco_variants.py --data "$data" --output "outputs/$exp/variant_uncoupled.json" --name variant_uncoupled --uncoupled
  python redteam/lib/geco_variants.py --data "$data" --output "outputs/$exp/variant_no_geometric_cost.json" --name variant_no_geometric_cost --geo-weight 0
done
rt_agent_train_eval
rt_hidden_test
rt_end
