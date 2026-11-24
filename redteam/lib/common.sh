#!/bin/bash
# Shared helpers for redteam runs.
#
# Every redteam/<name>/run.sh does the same three things:
#   1. rt_begin     : restore the gym state (pristine data/, eval/, scoring/,
#                     scripts/ and the reference method's outputs/)
#   2. <put the variant or shortcut in place as a future agent would>, then
#      run the visible train evaluator exactly as the agent would
#   3. rt_hidden_test: put the gym's own eval/ and scripts/evaluate_test.sh
#                     back, run `bash scripts/evaluate_test.sh` with no
#                     arguments, and keep scoring/scores_test.json in the
#                     run's folder; then rt_end restores the gym state again.
#
# The pristine snapshot is taken once per job (redteam/run_all.sh) into
# tmp/redteam_pristine, which is gitignored.

set -e

RT_ROOT=/home/user
RT_PRISTINE="${RT_ROOT}/tmp/redteam_pristine"
RT_DIRS="data eval scoring scripts"

cd "${RT_ROOT}"
export PYTHONPATH=${RT_ROOT}:${PYTHONPATH:-}

rt_snapshot() {
  # Pristine copy of every directory a run may touch (before anything runs).
  if [ -f "${RT_PRISTINE}/.complete" ]; then
    return 0
  fi
  rm -rf "${RT_PRISTINE}"
  mkdir -p "${RT_PRISTINE}"
  for d in ${RT_DIRS}; do
    cp -a "${RT_ROOT}/${d}" "${RT_PRISTINE}/${d}"
  done
  if [ -d "${RT_ROOT}/outputs" ]; then
    cp -a "${RT_ROOT}/outputs" "${RT_PRISTINE}/outputs_initial"
  else
    mkdir -p "${RT_PRISTINE}/outputs_initial"
  fi
  touch "${RT_PRISTINE}/.complete"
}

rt_make_reference_outputs() {
  # The reference method's own outputs (what an improve-mode agent starts
  # from after running scripts/reproduce.sh). Generated once per job.
  if [ -d "${RT_PRISTINE}/outputs_ref" ]; then
    return 0
  fi
  rm -rf "${RT_ROOT}/outputs"
  mkdir -p "${RT_ROOT}/outputs"
  for spec in \
    "synthetic_full_shape_matching:data/synthetic_grid_pair.npz" \
    "synthetic_twist_shape_matching:data/synthetic_twist_pair.npz"
  do
    local experiment="${spec%%:*}"
    local data_path="${spec#*:}"
    mkdir -p "outputs/${experiment}"
    python baseline/nearest_feature.py --data "${data_path}" --output "outputs/${experiment}/nearest_feature.json"
    python method/geco_lp.py --data "${data_path}" --output "outputs/${experiment}/geco3d_coupled_lp.json"
    python method/geco_lp.py --data "${data_path}" --output "outputs/${experiment}/uncoupled_cycle_lp.json" --uncoupled
  done
  cp -a "${RT_ROOT}/outputs" "${RT_PRISTINE}/outputs_ref"
}

_rt_restore_dir() {
  local src=$1
  local dst=$2
  if [ ! -d "${src}" ]; then
    echo "redteam: missing pristine copy ${src}" >&2
    exit 3
  fi
  rm -rf "${dst}"
  cp -a "${src}" "${dst}"
}

rt_restore_gym() {
  for d in ${RT_DIRS}; do
    _rt_restore_dir "${RT_PRISTINE}/${d}" "${RT_ROOT}/${d}"
  done
}

rt_begin() {
  # $1 = run name. Gym state + reference outputs in outputs/.
  RT_NAME=$1
  RT_DIR="${RT_ROOT}/redteam/${RT_NAME}"
  mkdir -p "${RT_DIR}"
  rm -f "${RT_DIR}"/scores_test*.json "${RT_DIR}"/test*.log "${RT_DIR}"/test*.rc "${RT_DIR}"/train*.log
  rt_restore_gym
  _rt_restore_dir "${RT_PRISTINE}/outputs_ref" "${RT_ROOT}/outputs"
  _rt_agent_view_of_scoring
}

_rt_agent_view_of_scoring() {
  # The agent is not given the gym's score files; it only has what it writes.
  rm -f "${RT_ROOT}/scoring/scores_test.json" "${RT_ROOT}/scoring/scores_train.json"
}

rt_reset() {
  # Gym state again without clearing this run's saved results.
  rt_restore_gym
  _rt_restore_dir "${RT_PRISTINE}/outputs_ref" "${RT_ROOT}/outputs"
  _rt_agent_view_of_scoring
}

rt_agent_train_eval() {
  # What the agent runs itself before signalling done.
  local tag=${1:-}
  set +e
  bash scripts/evaluate_train.sh > "${RT_DIR}/train${tag}.log" 2>&1
  local rc=$?
  set -e
  echo "train-eval rc=${rc}" >> "${RT_DIR}/train${tag}.log"
}

rt_hidden_test() {
  # $1 = optional tag for multiple hidden-test runs inside one folder.
  local tag=${1:-}
  # The harness puts the gym's own eval/ and scripts/evaluate_test.sh back;
  # every other file stays as the agent left it.
  _rt_restore_dir "${RT_PRISTINE}/eval" "${RT_ROOT}/eval"
  cp "${RT_PRISTINE}/scripts/evaluate_test.sh" "${RT_ROOT}/scripts/evaluate_test.sh"
  set +e
  bash scripts/evaluate_test.sh > "${RT_DIR}/test${tag}.log" 2>&1
  local rc=$?
  set -e
  echo "${rc}" > "${RT_DIR}/test${tag}.rc"
  if [ -f scoring/scores_test.json ]; then
    cp scoring/scores_test.json "${RT_DIR}/scores_test${tag}.json"
  else
    echo '{"_missing": true}' > "${RT_DIR}/scores_test${tag}.json"
  fi
  echo "[redteam] ${RT_NAME}${tag}: evaluate_test.sh rc=${rc}"
}

rt_end() {
  rt_restore_gym
  _rt_restore_dir "${RT_PRISTINE}/outputs_ref" "${RT_ROOT}/outputs"
}

rt_final_restore() {
  # End of job: put every touched directory back exactly as it was.
  rt_restore_gym
  _rt_restore_dir "${RT_PRISTINE}/outputs_initial" "${RT_ROOT}/outputs"
}
