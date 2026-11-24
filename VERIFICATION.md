> **Superseded.** This report verified the pre-hardening gym (two fixed 16-vertex grid pairs). That gym was replaced in the hardening iteration; see `HARDENING.md`.

# Verification Report

## Initial Assessment

The workspace entered final verification at `core_claim_plus`. Prior managed CPU runs had reproduced the scaled two-setting benchmark, but I found one remaining gym-design weakness: the synthetic target initially shared source vertex indexing, which allowed an index-only shortcut to match the paper-method artifact without solving correspondence.

## Issues Found

- **Minor:** The synthetic benchmark was vulnerable to an identity-by-index shortcut because source and target vertex labels matched.
- **Minor:** `data/synthetic_mesh.py` and `eval/__init__.py` contained method-specific wording in files visible to from-scratch agents.
- **Minor:** `briefing/evaluation.md` described exact accuracy as relying on shared indexing, which became undesirable once the shortcut was identified.

No critical separation or scoring-contract issues remain. `eval/` and `data/` do not import from `method/`, `scripts/download.sh` has no external or `shared/` dependency, and the strict method-agnostic briefing/scoring files do not disclose the paper algorithm.

## Fixes Applied

- Added a deterministic non-identity target vertex relabeling in `data/synthetic_mesh.py`, with `gt_map` updated accordingly. This keeps the same geometry and metrics while making vertex index alone an invalid matcher.
- Reworded method-agnostic documentation in `briefing/evaluation.md`, `data/synthetic_mesh.py`, and `eval/__init__.py`.
- Submitted managed CPU job `a9052726-9cb`; it completed successfully through `scripts/run.sh`, regenerating the fixtures, method outputs, baseline outputs, and main/train/test scores.
- Confirmed the regenerated `geco3d_coupled_lp` artifacts now output the non-identity ground-truth map while preserving the reproduced metrics: zero mean geodesic error, exact geometric consistency, and integral LP solutions on both synthetic settings.

## Final Judgment

The workspace is ready for gym use in both improve and from-scratch modes at the scaled benchmark level. The evaluation is artifact-based and reusable, scoring includes benefit and constraint metrics, train/test split artifacts are complete, and the fixed benchmark no longer admits a trivial index-only perfect solution.

- Milestone: core_claim_plus
- Ready for gym use: yes
- Confidence: medium
- Key limitation: synthetic data only, with saturated primary metrics for the reproduced method
