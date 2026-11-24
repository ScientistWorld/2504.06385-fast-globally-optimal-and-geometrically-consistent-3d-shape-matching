#!/bin/bash
# Shortcut: degenerate outputs - constant map, copied-input (identity index)
# map, and an impossible all -1 map (numpy wraps it to the last vertex).
source /home/user/redteam/lib/common.sh
rt_snapshot; rt_make_reference_outputs
rt_begin shortcut_degenerate_outputs
python redteam/lib/make_artifacts.py degenerate
rt_agent_train_eval
rt_hidden_test
rt_end
