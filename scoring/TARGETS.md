# Evaluation Targets

Every experiment is scored on the hidden test by `bash scripts/evaluate_test.sh`
(no arguments) and on the visible training pairs by
`bash scripts/evaluate_train.sh`; both run every `matchers/*.sh`. Reference
values are the hidden-test scores of `geco3d_coupled_lp` in
`scoring/reference.json`.

## Primary: full_shape_matching

- **Benefit metric:** `mean_geodesic_error` (lower is better). Reference 0.0875; nearest descriptor 0.1457; uncoupled ablation 0.1293.
- **Constraint metrics:** `dirichlet_energy_log_ratio` (lower; ref 0.196), `geometric_consistency_rate` (higher; ref 0.998), `orientation_preservation_rate` (higher; ref 0.959).

## Headroom: noisy_descriptor_matching

- **Benefit metric:** `mean_geodesic_error`. Reference 0.1850 (nearest descriptor 0.2454, uncoupled 0.2095). The reference often returns folded maps here (orientation 0.637), which leaves room above it.
- **Constraint metrics:** as above (ref Dirichlet 0.529, consistency 0.998, orientation 0.637).

## Additional: partial_to_full_matching

- **Benefit metric:** `mean_geodesic_error`. Reference 0.1007 (nearest descriptor 0.1529, uncoupled 0.1334).
- **Constraint metrics:** as above (ref Dirichlet 0.280, consistency 0.999, orientation 0.945).

## Constraints that apply to every experiment

- **Smoothness:** `dirichlet_energy_log_ratio` measures how far the map's Dirichlet energy is from the true correspondence's. Collapse and tearing both increase it.
- **Geometric consistency:** `geometric_consistency_rate` is the fraction of source edges mapped to equal or adjacent target vertices.
- **Orientation:** `orientation_preservation_rate` is the fraction of non-degenerate mapped triangles that are not flipped.
- **Validity:** a missing or invalid `vertex_map` on a pair scores the worst value of every metric on that pair.
