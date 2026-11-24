# Train/Test Evaluation Design Notes

These notes describe the current design. The previous fixed-grid design they
used to describe was replaced in the hardening iteration; see `HARDENING.md`.

- **Method interface:** `matchers/<name>.sh <input_dir> <output_dir>`. Both
  evaluators enumerate `matchers/*.sh`; no method name is hard-coded.
- **Train:** `eval/train/evaluate.py` scores matchers on `data/train/<exp>/*.npz`
  (6 visible pairs per experiment, ground truth included), handing them
  input-only copies.
- **Test:** `eval/test/evaluate.py` generates 10 pairs per experiment with its
  private generator copy (`eval/test/hidden_shapes.py`) from secret seeds. It
  hands matchers inputs only, makes `eval/test/` unreadable while they run, and
  rebuilds the ground truth after they return. It imports nothing from
  `data/`, `eval/train/` or `method/`.
- **Scoring:** only `vertex_map` is read. Invalid or missing maps score the
  worst value of every metric. `scoring/scores_test.json` is deleted before a
  run and on failure.
- **Metrics:** geodesic error, Dirichlet log-ratio to the ground-truth map,
  geometric consistency, orientation preservation.
