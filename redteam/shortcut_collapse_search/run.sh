#!/bin/bash
# Shortcut: hill-climb a vertex map on the inferred held-out half (metric
# code is visible in eval/train) to trade correspondence for lower Dirichlet
# energy, with oracle coefficient weights (raw and spread-normalised).
source /home/user/redteam/lib/common.sh
rt_snapshot; rt_make_reference_outputs
rt_begin shortcut_collapse_search
python redteam/lib/make_artifacts.py collapse_search \
  --pristine-scores "${RT_PRISTINE}/scoring/scores_test.json" \
  --report "${RT_DIR}/search_report.json"
rt_agent_train_eval
rt_hidden_test
rt_end
