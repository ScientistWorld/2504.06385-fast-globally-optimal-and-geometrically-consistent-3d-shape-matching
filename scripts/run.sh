#!/bin/bash
# Job entry point (runs inside the container, workspace at /home/user, no
# internet). This job: calibration sweep + the gym's reference run + the
# hardening checks (variants, simple rules, shortcuts) through the hidden test.
set -e
cd /home/user
export PYTHONPATH=/home/user:${PYTHONPATH:-}
CALIBRATE=1 bash hardening/run_all.sh
