# Reproduction Milestones

**Current: core_claim**

## Progress Log

### [2026-06-12 01:05] - core_claim
- Audited the existing implementation and confirmed it implements the paper's GeCo3D computation at small scale: triangle surface cycles, product-graph edge variables, flow conservation, per-edge injectivity, opposite-edge coupling, and LP relaxation.
- Verified evaluation separation: `eval/` reads JSON artifacts and does not import `method/`.
- Ran `python validate.py --compare`; scoring and structural checks passed.

### [2026-06-12 00:49] - core_claim
- Completed a scaled, portable full-shape-matching reproduction on the tracked synthetic mesh pair.
- The GeCo3D coupled product-graph LP achieved zero mean geodesic error, exact vertex accuracy 1.0, geometric consistency rate 1.0, and integral LP solution on the benchmark.
- Descriptor nearest-neighbour and uncoupled cycle-LP baselines were worse on both correspondence accuracy and geometric consistency, supporting the paper's central claim in the scaled setting.

## Stop Justification
- Not stopped. Submitting a clean CPU reproducibility job to verify the packaged scripts and container setup.
