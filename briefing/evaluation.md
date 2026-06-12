# Evaluation

## Metrics

Mean geodesic error measures the average target-surface shortest-path distance between the predicted target vertex and the ground-truth target vertex, normalized by the square root of target surface area. Lower is better.

Dirichlet energy measures how much the predicted map stretches mesh edges on average. Lower is better.

Geometric consistency rate is the fraction of source mesh edges whose endpoints map to the same or adjacent target vertices. Higher is better.

Exact vertex accuracy is reported for the synthetic benchmark because its source and target meshes share vertex indexing. Higher is better.

For LP-based methods, maximum fractionality reports how far the relaxed solution is from an integral 0/1 solution. Lower is better; zero indicates a tight LP relaxation.

## Baselines and Targets

The paper reports full-shape matching results on FAUST, SMAL, DT4D-H, and BeCoS, plus partial-to-full SHREC'16 results. The portable reproduction uses a tracked synthetic mesh pair with known correspondence and compares against a descriptor-only nearest-neighbor baseline plus an uncoupled cycle LP ablation.

## Evaluation Protocol

Methods write JSON artifacts in `outputs/` with a `vertex_map` field. `scripts/evaluate.sh` calls only `eval/` code, reads those artifacts, computes metrics on the fixed mesh pair in `data/synthetic_grid_pair.npz`, and writes `scoring/scores.json`.
