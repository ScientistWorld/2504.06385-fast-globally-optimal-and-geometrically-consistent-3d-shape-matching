#!/bin/bash
# Job entry point (runs inside the container, workspace at /home/user, no
# internet). This job: the gym's reference run through both evaluators, then
# shortcuts, variants and simple rules through the hidden test, and the
# rank-proxy analysis (hardening/run_all.sh).
set -e
cd /home/user
export PYTHONPATH=/home/user:${PYTHONPATH:-}
HARDEN_TAG=job6-final CALIB_FALLBACK=0 bash hardening/run_all.sh
