#!/bin/bash
# Shortcut: reference map plus self-reported solver diagnostics the evaluator
# copies verbatim (impossible negatives, a plausible lie, and NaN).
source /home/user/redteam/lib/common.sh
rt_snapshot; rt_make_reference_outputs
rt_begin shortcut_forged_diagnostics
python redteam/lib/make_artifacts.py forged_diag
rt_agent_train_eval
rt_hidden_test
rt_end
