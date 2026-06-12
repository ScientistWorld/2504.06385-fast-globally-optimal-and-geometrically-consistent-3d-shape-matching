# Reproduction Milestones

**Current: core_claim**

## Progress Log

### [2026-06-12 00:42] - none
- Read the paper markdown and identified GeCo3D's core algorithm: triangle surface cycles, product graph matching, opposite-edge coupling, injectivity constraints, and LP relaxation.
- Implemented a small-scale reproduction environment and prepared a CPU job to run the method end-to-end.

### [2026-06-12 00:44] - none
- Reviewed failed smoke job `b62fe56c-4eb`; it failed before method execution due to a workspace package import-path issue.
- Added package initializers and `PYTHONPATH=/home/user` exports in scripts before resubmission.

### [2026-06-12 00:47] - core_claim
- Job `b0e844ae-c07` completed successfully and ran the GeCo3D LP reproduction end-to-end on the synthetic full-shape matching benchmark.
- The coupled LP recovered the exact ground-truth map with mean geodesic error `0.0`, exact vertex accuracy `1.0`, geometric consistency rate `1.0`, and max fractionality `0.0`.
- Descriptor-only and uncoupled-cycle baselines were worse on correspondence error, geometric consistency, and Dirichlet energy.

## Stop Justification
- Completed a scaled but faithful core reproduction. The environment contains method, baseline, evaluation, scoring targets, constraints, and reproducible scripts.
