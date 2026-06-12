#!/bin/bash
# Visible train-slice evaluation for future method-development iterations.
#
# Mirrors scripts/evaluate.sh: it reads method JSON artifacts from outputs/
# and writes a score file under scoring/. Positional arguments are accepted
# for compatibility with the existing evaluator contract but do not narrow
# the method set; methods are enumerated from output artifacts.

set -e

cd /home/user
export PYTHONPATH=/home/user:${PYTHONPATH:-}

mkdir -p scoring

python eval/train/evaluate.py --outputs outputs --scores scoring/scores_train.json "$@"
