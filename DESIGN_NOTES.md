# Train/Test Evaluation Design Notes

## Checked

- Read `eval/train/evaluate.py`, `eval/test/evaluate.py`, `scripts/evaluate_train.sh`, `scripts/evaluate_test.sh`, and `scoring/reference.json`.
- Confirmed the wrapper scripts point at the intended split folders and write `scoring/scores_train.json` and `scoring/scores_test.json`.
- Confirmed the split evaluators read method artifacts from `outputs/` instead of importing or rerunning `method/`.
- Confirmed there are no `scoring/scores_train.json` or `scoring/scores_test.json` stubs at handoff.
- Checked for forbidden paper-agreement metric names and wall-clock speed metrics in the train/test design surface.
- Ran only `bash -n` on the two wrapper scripts; no evaluation or compute job was run.

## Changed

- Added `_slice` markers to train and test score files so artifacts are not byte-identical in shape.
- Added `face_orientation_consistency_rate` to both split evaluators. This catches maps that preserve some edges while flipping or tearing local triangle orientation, which is directly relevant to the paper's geometric-consistency claim.
- Added `unique_target_fraction` to both split evaluators. This penalizes collapsed many-to-one correspondences that can look artificially smooth or locally adjacent.
- Added both new metrics to the synthetic experiments in `scoring/reference.json` with moderate coefficients.
- Added required one-sentence descriptions to all metric definitions in `scoring/reference.json`.

## Runtime Concerns for Next Iteration

- The tracked synthetic `.npz` files include `gt_map`, and in these fixtures the ground-truth map is the identity. A future agent that reads the visible data and emits the identity map can score well on both the visible and held-out vertex slices. The extra orientation and injectivity metrics sharpen shortcut detection for collapsed or locally inconsistent maps, but they cannot fix this identity-map leakage by themselves.
- The train/test split is spatial: lower-half vertices for train and upper-half vertices for test. This is calibrated and lightweight, but still small. If the allowed surface expands later, a stronger held-out design would use separate hidden synthetic pairs or withhold ground-truth correspondences from method-visible data.
- The new metrics are computed by `eval/train/` and `eval/test/`. The legacy unsplit evaluator in `eval/metrics.py` was not modified in this pass because the requested edit surface was limited to the train/test split.
