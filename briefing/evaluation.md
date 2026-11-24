# Evaluation

## Submitting a method

A method is a shell script `matchers/<name>.sh`; `<name>` is the method's key
in the score files. The evaluators call it as

    bash matchers/<name>.sh <input_dir> <output_dir>

`<input_dir>` holds one `<pair_id>.npz` per pair with the arrays
`source_vertices (n,3)`, `source_faces (f,3)`, `source_descriptors (n,8)`,
`target_vertices (m,3)`, `target_faces (g,3)`, `target_descriptors (m,8)`.
Faces are consistently oriented (outward). The script must write
`<output_dir>/<pair_id>.json` containing `{"vertex_map": [...]}`: one integer
target-vertex index in `[0, m)` per source vertex. Every other field in the
JSON is ignored; the evaluator recomputes every number itself.

A pair whose output is missing, unparsable, of the wrong length, non-integer or
out of range scores the worst value of every metric. A crashing script scores
the worst value on every pair. Every script in `matchers/` is always scored.

## Splits

- **Train (visible):** `bash scripts/evaluate_train.sh` runs every matcher on
  the 6 pairs per experiment in `data/train/` (ground truth included in those
  files) and writes `scoring/scores_train.json`. `scripts/evaluate.sh` does
  the same and writes `scoring/scores.json`.
- **Test (hidden):** `bash scripts/evaluate_test.sh` (no arguments) runs every
  matcher on 10 further pairs per experiment drawn from the same distribution
  but generated only at test time, and writes `scoring/scores_test.json`.
  Matchers receive inputs only.

The method is run on unseen pairs at test time, so nothing is trained or tuned
on the test pairs.

## Metrics (per pair, averaged over the pairs of an experiment)

- `mean_geodesic_error` (lower is better, primary): mean over source vertices
  of the geodesic distance on the target mesh (shortest path along mesh edges)
  between the predicted and the ground-truth target vertex, divided by the
  square root of the target surface area.
- `dirichlet_energy_log_ratio` (lower is better): `|log(E(map) / E(gt map))|`,
  where `E` is the cotangent Dirichlet energy of the mapped target positions
  over the source mesh. 0 means as smooth as the true correspondence. A
  collapsed map (too little energy) and a torn map (too much) both score
  worse. Capped at 5.
- `geometric_consistency_rate` (higher is better): fraction of source mesh
  edges whose endpoints map to the same or to adjacent target vertices.
- `orientation_preservation_rate` (higher is better): among source triangles
  whose three vertices map to three distinct target vertices, the fraction
  whose image has the orientation of the target surface. Folded or mirrored
  maps score low; 0 if every triangle collapses.

## Experiments and weights

| experiment | weight | what changes |
|---|---|---|
| `full_shape_matching` | 0.40 | full-to-full, moderately noisy descriptors |
| `noisy_descriptor_matching` | 0.35 | much noisier, more symmetric descriptors |
| `partial_to_full_matching` | 0.25 | a random cap (about 25% of the source surface) is removed |

Coefficients per metric (same in every experiment): geodesic error 1.0,
Dirichlet log-ratio 0.5, consistency 0.3, orientation 0.3.

## Baselines

`nearest_feature` (per-vertex nearest descriptor) and `uncoupled_cycle_lp`
are shipped in `matchers/` together with the reference method. Current
hidden-test numbers are in `scoring/reference.json`.
