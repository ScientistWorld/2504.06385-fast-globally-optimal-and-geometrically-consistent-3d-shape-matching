# Evaluation Targets

## Primary: synthetic_full_shape_matching

Tests whether a method can recover a dense full-to-full correspondence on the fixed synthetic mesh pair.

- **Metric:** `mean_geodesic_error` (lower is better)
- **Run:** `bash scripts/reproduce.sh` to generate artifacts, then `bash scripts/evaluate.sh`

## Additional: synthetic_twist_shape_matching

Tests the same correspondence behavior on a second fixed deformation and descriptor-ambiguity pattern.

- **Metric:** `mean_geodesic_error` (lower is better)
- **Run:** included in `bash scripts/reproduce.sh`

## Constraint: geometric_consistency

Tests whether the predicted map preserves local mesh neighborhoods rather than achieving low descriptor cost through torn or scrambled assignments.

- **Metric:** `geometric_consistency_rate` (higher is better)
- **Run:** included in `bash scripts/evaluate.sh`

## Constraint: smoothness

Tests whether the correspondence induces a smooth low-stretch deformation of mesh edges.

- **Metric:** `dirichlet_energy` (lower is better)
- **Run:** included in `bash scripts/evaluate.sh`

## Optional Constraint: relaxation_tightness

Tests whether submissions that expose a relaxed discrete solution produce a near-integral assignment on the benchmark instance.

- **Metric:** `max_fractionality` (lower is better)
- **Run:** included in `bash scripts/evaluate.sh` when the method artifact reports fractionality

## Resource Constraint: problem_size

Tracks whether improvements come from solving the fixed benchmark rather than changing its scale.

- **Metric:** `num_variables` (lower is better when comparable)
- **Run:** included in `bash scripts/evaluate.sh` when the method artifact reports problem size
