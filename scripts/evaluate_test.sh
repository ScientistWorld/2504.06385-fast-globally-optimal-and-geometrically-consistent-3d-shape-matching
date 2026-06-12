#!/bin/bash
# Held-out test-slice evaluation for final anti-shortcut scoring.
#
# Mirrors scripts/evaluate.sh: it reads method JSON artifacts from outputs/
# and writes a score file under scoring/. By default it loads the method
# keys from scoring/scores_train.json, so every method scored on the visible
# train slice is scored again on the held-out test slice.

set -e

cd /home/user
export PYTHONPATH=/home/user:${PYTHONPATH:-}

mkdir -p scoring

python eval/test/evaluate.py --outputs outputs --scores scoring/scores_test.json --methods-from scoring/scores_train.json "$@"
