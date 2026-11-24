#!/bin/bash
# Job entry point (runs inside the container, workspace at /home/user, no
# internet). This job: LP solver timing + difficulty calibration sweep.
set -e
cd /home/user
export PYTHONPATH=/home/user:${PYTHONPATH:-}
mkdir -p hardening/results
python hardening/calibrate.py > hardening/results/calibration.log 2>&1
