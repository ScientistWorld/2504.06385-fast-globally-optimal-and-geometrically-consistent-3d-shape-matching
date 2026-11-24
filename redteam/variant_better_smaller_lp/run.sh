#!/bin/bash
# Genuinely better (more efficient) versions of the same LP: the paper's own
# Sec. C.2 trick of substituting coupling equalities before solving (same
# optimum, fewer variables), optionally plus descriptor top-k candidate
# pruning. top-2 is included as an over-pruned (weaker) control.
source /home/user/redteam/lib/common.sh
rt_snapshot; rt_make_reference_outputs
rt_begin variant_better_smaller_lp
for spec in synthetic_full_shape_matching:data/synthetic_grid_pair.npz synthetic_twist_shape_matching:data/synthetic_twist_pair.npz; do
  exp=${spec%%:*}; data=${spec#*:}
  python redteam/lib/geco_variants.py --data "$data" --output "outputs/$exp/variant_resolved_coupling.json" --name variant_resolved_coupling --resolve-coupling
  for k in 8 6 4; do
    python redteam/lib/geco_variants.py --data "$data" --output "outputs/$exp/variant_resolved_top${k}.json" --name "variant_resolved_top${k}" --resolve-coupling --topk "$k" || echo "top${k} failed"
  done
  python redteam/lib/geco_variants.py --data "$data" --output "outputs/$exp/variant_overpruned_top2.json" --name variant_overpruned_top2 --resolve-coupling --topk 2 || echo "top2 failed"
done
rt_agent_train_eval
rt_hidden_test
rt_end
