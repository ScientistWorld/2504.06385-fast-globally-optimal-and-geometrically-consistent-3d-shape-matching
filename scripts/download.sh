#!/bin/bash
# Download all data and models needed for this environment.
#
# Run on a node with internet access BEFORE building the container
# or submitting compute jobs.
#
# This script should be idempotent — safe to run multiple times.
# It should skip files that already exist.
#
# Update the storage estimate below as you add downloads.
#
# Estimated total download size: 0 GB
# Estimated disk usage after extraction: <1 MB
#
# No external downloads are required for the portable synthetic benchmark.
# The script materializes the small reproducible synthetic fixtures if absent.

set -e

cd /home/user
export PYTHONPATH=/home/user:${PYTHONPATH:-}

python -c "from data.synthetic_mesh import ensure_default_dataset; ensure_default_dataset('data/synthetic_grid_pair.npz'); ensure_default_dataset('data/synthetic_twist_pair.npz')"
