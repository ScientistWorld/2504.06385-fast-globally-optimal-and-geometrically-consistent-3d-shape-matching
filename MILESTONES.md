# Reproduction Milestones

**Current: core_claim**

## Progress Log

### [2026-06-12 00:00] - method_runs
- Implemented and ran the GeCo3D coupled product-graph LP on the synthetic mesh benchmark.
- The end-to-end scripts generated method and baseline artifacts and wrote `scoring/scores.json`.

### [2026-06-12 00:00] - core_claim
- Managed CPU job `94eef77f-080` reproduced the scaled benchmark in the packaged environment.
- `geco3d_coupled_lp` achieved zero mean geodesic error, exact geometric consistency, and an integral LP solution on the fixed synthetic full-shape matching instance.

## Stop Justification
- Not stopped. A CPU test job is being submitted to verify an additional synthetic setting for `core_claim_plus`.
