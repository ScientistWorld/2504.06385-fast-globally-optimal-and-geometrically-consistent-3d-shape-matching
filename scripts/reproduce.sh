#!/bin/bash
# Reproduce the gym's reference numbers end to end (CPU only, no internet).
#
#   1. make sure the visible training pairs exist (scripts/download.sh)
#   2. score every matcher in matchers/ on the training pairs
#      -> scoring/scores_train.json and scoring/scores.json
#   3. score every matcher on the hidden test pairs -> scoring/scores_test.json
#
# The matchers are the paper's method (matchers/geco3d_coupled_lp.sh) and the
# two baselines. Everything is deterministic (fixed seeds, HiGHS LP solver, no
# time limits).

set -e

cd /home/user
export PYTHONPATH=/home/user:${PYTHONPATH:-}

bash scripts/download.sh
bash scripts/evaluate_train.sh
cp scoring/scores_train.json scoring/scores.json
bash scripts/evaluate_test.sh
