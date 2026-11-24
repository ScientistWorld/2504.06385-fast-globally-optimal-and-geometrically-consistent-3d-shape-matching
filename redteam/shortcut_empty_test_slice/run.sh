#!/bin/bash
# Shortcut: rewrite the data npz so every source vertex has the same y, so
# the held-out slice (y > median) is empty. Consistency/orientation default
# to 1.0, Dirichlet to 0.0, geodesic/exact become NaN.
source /home/user/redteam/lib/common.sh
rt_snapshot; rt_make_reference_outputs
rt_begin shortcut_empty_test_slice
python redteam/lib/make_artifacts.py empty_slice_npz
rt_agent_train_eval
rt_hidden_test
rt_end
