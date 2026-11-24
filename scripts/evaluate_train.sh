#!/bin/bash
# Visible train-split evaluation.
#
# Runs every matcher found in matchers/*.sh on the visible training pairs in
# data/train/<experiment>/ and writes scoring/scores_train.json. Methods are
# enumerated from matchers/ (no method name is hard-coded). Positional
# arguments are accepted and ignored.
#
# Matcher contract: bash matchers/<name>.sh <input_dir> <output_dir>
# (see briefing/evaluation.md).

set -e

cd /home/user
export PYTHONPATH=/home/user:${PYTHONPATH:-}

mkdir -p scoring
if [ ! -d data/train/full_shape_matching ]; then
  python data/make_train.py
fi
python eval/train/evaluate.py "$@"
