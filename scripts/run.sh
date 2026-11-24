#!/bin/bash
# TEMPORARY (redteam iteration): run every redteam variant/shortcut/check.
# Restored from git at the end of the iteration.
set -e
cd /home/user
export PYTHONPATH=/home/user:${PYTHONPATH:-}
bash redteam/run_all.sh
