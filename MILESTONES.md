# Reproduction Milestones

**Current: core_claim**

## Progress Log

### [2026-06-12 01:12] - core_claim
- Managed CPU job `94eef77f-080` completed with exit code 0, running `scripts/run.sh` inside the packaged container environment.
- The job regenerated method, baseline, and uncoupled-ablation artifacts under `outputs/`; `scoring/scores.json` reports the coupled GeCo3D LP at zero mean geodesic error, exact vertex accuracy 1.0, geometric consistency rate 1.0, and integral LP solution.
- Re-ran `python validate.py --compare`; scoring and structural checks passed after the managed job.

### [2026-06-12 01:05] - core_claim
- Audited the existing implementation and confirmed it implements the paper's GeCo3D computation at small scale: triangle surface cycles, product-graph edge variables, flow conservation, per-edge injectivity, opposite-edge coupling, and LP relaxation.
- Verified evaluation separation: `eval/` reads JSON artifacts and does not import `method/`.
- Ran `python validate.py --compare`; scoring and structural checks passed.

### [2026-06-12 00:49] - core_claim
- Completed a scaled, portable full-shape-matching reproduction on the tracked synthetic mesh pair.
- The GeCo3D coupled product-graph LP achieved zero mean geodesic error, exact vertex accuracy 1.0, geometric consistency rate 1.0, and integral LP solution on the benchmark.
- Descriptor nearest-neighbour and uncoupled cycle-LP baselines were worse on both correspondence accuracy and geometric consistency, supporting the paper's central claim in the scaled setting.

## Stop Justification
- Stopping at `core_claim`: the packaged CPU reproduction job completed successfully and validates the paper's central claim on the scaled synthetic benchmark. Higher milestones would require adding additional mesh pairs or real benchmark datasets beyond the current portable core-claim environment.
