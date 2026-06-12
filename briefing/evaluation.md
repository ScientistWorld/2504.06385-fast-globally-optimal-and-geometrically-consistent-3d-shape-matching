# Evaluation

## Metrics

Mean geodesic error measures the average target-surface shortest-path distance between the predicted target vertex and the ground-truth target vertex, normalized by the square root of target surface area. Lower is better.

Dirichlet energy measures how much the predicted map stretches mesh edges on average. Lower is better.

Geometric consistency rate is the fraction of source mesh edges whose endpoints map to the same or adjacent target vertices. Higher is better.

Exact vertex accuracy is reported for the synthetic benchmark because its source and target meshes share vertex indexing. Higher is better.

Methods may optionally report solver diagnostics such as relaxation fractionality and problem size. These are treated as constraints when present so that improvements do not come only from easier or less discrete optimization problems.

## Baselines and Targets

The paper reports full-shape matching results on FAUST, SMAL, DT4D-H, and BeCoS, plus partial-to-full SHREC'16 results. The portable benchmark uses fixed synthetic mesh pairs with known correspondences and includes simple comparison artifacts to check that the evaluation distinguishes descriptor quality from neighborhood preservation.

## Evaluation Protocol

Methods write JSON artifacts under `outputs/<experiment>/` with a `vertex_map` field. `scripts/evaluate.sh` calls only `eval/` code, reads those artifacts, computes metrics on the fixed mesh pairs in `data/`, and writes `scoring/scores.json`.
