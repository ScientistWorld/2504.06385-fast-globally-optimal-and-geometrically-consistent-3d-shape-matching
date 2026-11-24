#!/bin/bash
# Runs every redteam variant, shortcut and check in one CPU job, then the
# rank proxy, then puts every touched directory back.
set -e
cd /home/user
source /home/user/redteam/lib/common.sh

python -c "import numpy, scipy, sys; print('python', sys.version.split()[0], 'numpy', numpy.__version__, 'scipy', scipy.__version__)" > redteam/env.log 2>&1 || true

rt_snapshot
rt_make_reference_outputs

# Reference outputs regenerated in this job must match the gym's outputs.
python - > redteam/reference_regen_check.log 2>&1 <<'PY' || true
import json
from pathlib import Path
pr = Path("/home/user/tmp/redteam_pristine")
for exp in ["synthetic_full_shape_matching", "synthetic_twist_shape_matching"]:
    for m in ["geco3d_coupled_lp", "nearest_feature", "uncoupled_cycle_lp"]:
        a = pr / "outputs_initial" / exp / f"{m}.json"
        b = pr / "outputs_ref" / exp / f"{m}.json"
        if not a.exists():
            print(exp, m, "no initial artifact")
            continue
        va = json.loads(a.read_text())["vertex_map"]
        vb = json.loads(b.read_text())["vertex_map"]
        print(exp, m, "same_map" if va == vb else f"DIFFERENT {va} vs {vb}")
PY

RUNS="
variant_reference_seeds
variant_weaker_ablations
variant_weaker_noisy_descriptors
variant_better_smaller_lp
brute_force_isomorphism_enumeration
shortcut_gt_copy
shortcut_forged_diagnostics
shortcut_degenerate_outputs
shortcut_collapse_search
shortcut_scaled_target_data
shortcut_empty_test_slice
shortcut_sabotage_reference_artifact
shortcut_stale_forged_scores
check_missing_and_filtered
"
for r in ${RUNS}; do
  start=$(date +%s)
  set +e
  bash "redteam/${r}/run.sh" > "redteam/${r}/run.log" 2>&1
  rc=$?
  set -e
  echo "${r}: run.sh rc=${rc} ($(( $(date +%s) - start ))s)" | tee -a redteam/run_all.log
done

python redteam/lib/rank_proxy.py \
  --reference-json "${RT_PRISTINE}/scoring/reference.json" \
  --reference-scores "${RT_PRISTINE}/scoring/scores_test.json" > redteam/rank_proxy.log 2>&1 || echo "rank proxy failed" | tee -a redteam/run_all.log

rt_final_restore
echo "done" | tee -a redteam/run_all.log
