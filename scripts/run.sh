#!/bin/bash
# Job entry point (runs inside the container, workspace at /home/user, no
# internet). Reproduces the gym's reference numbers end to end:
# scoring/scores_train.json, scoring/scores.json and scoring/scores_test.json.
# (The hardening checks are in hardening/run_all.sh.)
set -e
cd /home/user
export PYTHONPATH=/home/user:${PYTHONPATH:-}
bash scripts/reproduce.sh
