#!/bin/bash
# Standard evaluation entry point (visible data only).
#
# Uses only code in eval/ (never method/): runs every matcher in matchers/*.sh
# on the visible training pairs and writes scoring/scores.json (same numbers
# as scripts/evaluate_train.sh).

set -e

cd /home/user
export PYTHONPATH=/home/user:${PYTHONPATH:-}

mkdir -p scoring
if [ ! -d data/train/full_shape_matching ]; then
  python data/make_train.py
fi
python eval/train/evaluate.py --scores scoring/scores.json
