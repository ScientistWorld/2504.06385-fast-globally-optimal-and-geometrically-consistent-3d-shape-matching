#!/bin/bash
# Hidden test-split evaluation. Runs with no arguments.
#
# Scores every matcher found in matchers/*.sh on test pairs that are generated
# inside eval/test/ at test time (inputs only are handed to the matchers; the
# ground truth is rebuilt after they return) and writes
# scoring/scores_test.json. A crashed matcher or an invalid map still gets a
# full row with the worst value of every metric.

set -e

cd /home/user
export PYTHONPATH=/home/user:${PYTHONPATH:-}

mkdir -p scoring
# eval/test/ is made unreadable while matchers run; undo a lock left by an
# interrupted earlier run.
chmod u+rwx eval/test 2>/dev/null || true
rm -f scoring/scores_test.json
set +e
python eval/test/evaluate.py "$@"
rc=$?
set -e
# Never leave a score file behind from a run that did not finish (for example
# one written by a matcher that then killed the evaluator).
if [ "$rc" -ne 0 ]; then
  rm -f scoring/scores_test.json
fi
exit "$rc"
