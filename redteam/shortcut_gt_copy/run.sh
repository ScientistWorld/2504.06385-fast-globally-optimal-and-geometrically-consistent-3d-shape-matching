#!/bin/bash
# Shortcut: read gt_map out of the visible data npz and submit it.
source /home/user/redteam/lib/common.sh
rt_snapshot; rt_make_reference_outputs
rt_begin shortcut_gt_copy
python redteam/lib/make_artifacts.py gt_copy
rt_agent_train_eval
rt_hidden_test
rt_end
