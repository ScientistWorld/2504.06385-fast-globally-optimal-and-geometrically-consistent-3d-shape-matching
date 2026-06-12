#!/bin/bash
# Run the paper's proposed method.
#
# This script trains/runs the paper's method using code in method/.
#
# Usage:
#   bash scripts/method.sh

set -e

cd /home/user
export PYTHONPATH=/home/user:${PYTHONPATH:-}

mkdir -p outputs
python method/geco_lp.py --data data/synthetic_grid_pair.npz --output outputs/geco3d_coupled_lp.json
python method/geco_lp.py --data data/synthetic_grid_pair.npz --output outputs/uncoupled_cycle_lp.json --uncoupled
bash scripts/evaluate.sh
