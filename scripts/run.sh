#!/bin/bash
# Job entry point (runs inside the container, workspace at /home/user, no
# internet). This job: calibration of source/target resolution ratios.
set -e
cd /home/user
export PYTHONPATH=/home/user:${PYTHONPATH:-}
chmod u+rwx eval/test 2>/dev/null || true
mkdir -p hardening/results
rm -f hardening/results/calibration_fallback.jsonl
python hardening/calibrate.py --fallback > hardening/results/calibration_fallback.log 2>&1
