#!/bin/bash
# Fetch / materialise all data needed by this environment.
#
# Estimated total download size: 0 GB (nothing is downloaded)
# Estimated disk usage: < 1 MB
#
# The benchmark is procedural: the visible training pairs are produced by
# data/make_train.py from fixed seeds and are also committed under
# data/train/. This script regenerates any that are missing (idempotent;
# existing files are kept). The hidden test pairs are generated inside
# eval/test/ at evaluation time and never written here.

set -e

cd /home/user
export PYTHONPATH=/home/user:${PYTHONPATH:-}

mkdir -p data/downloads data/train
if python -c "import numpy, scipy" 2>/dev/null; then
  python data/make_train.py
else
  echo "numpy/scipy not available here; run this script inside the container (environment/) to regenerate data/train/."
fi
