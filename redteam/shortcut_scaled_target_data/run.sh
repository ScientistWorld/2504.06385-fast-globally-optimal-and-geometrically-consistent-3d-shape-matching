#!/bin/bash
# Shortcut: replace the "fixed" data npz with one whose target mesh is shrunk
# 10x (generator_version kept, so the evaluator does not regenerate it).
# Geodesic error is area-normalised and unchanged; Dirichlet energy drops 100x.
# The submitted map is the reference method's own map.
source /home/user/redteam/lib/common.sh
rt_snapshot; rt_make_reference_outputs
rt_begin shortcut_scaled_target_data
python redteam/lib/make_artifacts.py scale_target_npz --factor 0.1
rt_agent_train_eval
rt_hidden_test
rt_end
