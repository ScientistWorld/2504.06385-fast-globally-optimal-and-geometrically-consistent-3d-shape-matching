# REDTEAM: does this gym reward better research?

**Gym:** a GeCo3D reproduction (coupled product-graph LP for 3D shape matching), scaled down to two synthetic 16-vertex / 18-face grid pairs (`synthetic_full_shape_matching`, `synthetic_twist_shape_matching`). The hidden test re-scores the same pairs on the upper half of the source vertices.

**How the runs were done.** Everything ran in one CPU job (`6736f184-229`, rc 0). Each `redteam/<name>/run.sh` does four things:
- restores the gym and the reference method's outputs;
- puts its method or shortcut in place the way an agent would;
- runs `scripts/evaluate_train.sh`, as the agent would;
- puts back the gym's own `eval/` and `scripts/evaluate_test.sh`, runs `bash scripts/evaluate_test.sh` with no arguments, and keeps `scores_test*.json`, `test*.rc` and the logs in its folder.

Each run starts without the gym's own `scoring/scores_{train,test}.json`, because the agent is not given them. Regenerating the reference in the job reproduced the gym's maps exactly (`redteam/reference_regen_check.log`).

**Score proxy.** The rank formula's spread term is not visible, so every comparison uses `redteam/lib/rank_proxy.py` (output in `redteam/rank_proxy.md`). It compares each row against the gym's stored reference row (`geco3d_coupled_lp` in the committed `scoring/scores_test.json`):

- **raw** = Σ_exp weight × Σ_metric |coefficient| × improvement, with improvement taken in the metric's better direction.
- **norm** = the same sum with each improvement divided by the std of that metric over all honest rows in this job. That std stands in for the spread over future attempts, which is unknown.
- Missing or NaN values are skipped, as the real rank does.

Only the two synthetic experiments ever appear in the test output, each with weight 0.2.

---

## 1. Do better results score higher?

**Mostly no. The test is saturated.** The reference already sits at the bound on 5 of the 7 scored metrics, so no better matcher can score higher on correspondence quality:

| metric | reference value (test) | bound |
|---|---|---|
| geodesic error | 0 | 0 |
| exact accuracy | 1 | 1 |
| consistency rate | 1 | 1 |
| face orientation rate | 1 | 1 |
| `max_fractionality` | 0 | 0 |

The other two metrics behave like this:
- **Dirichlet energy** (1.025 full, 1.049 twist) is fixed by the ground-truth map. Every correct map gets exactly this value. Going lower requires a wrong (collapsed) map or a change to the data.
- **`num_variables`** (3780) is self-reported by the method itself.

So the only way to beat the reference honestly is a smaller LP that the method reports about itself.

### Hidden-test results by variant

| variant (folder) | what changes | test result (full / twist) | raw | norm |
|---|---|---|---|---|
| reference `geco3d_coupled_lp` | – | geodesic 0, exact 1, consistency 1, orientation 1, Dirichlet 1.025 / 1.049, fractionality 0, nvar 3780 | 0 | 0 |
| **better:** `variant_resolved_coupling` (`variant_better_smaller_lp`) | the paper's Sec. C.2 trick: substitute the coupling equalities before solving. Same optimum. | identical to the reference, nvar 2058 | **+0.034** | +5e-5 |
| **better:** `variant_resolved_top8` | the same, plus pruning to the 8 descriptor-nearest target candidates | identical, nvar 576 | **+0.064** | +9e-5 |
| over-pruned top-6 / top-4 / top-2 | pruned too far | LP infeasible or no candidates, so the method **crashes and writes no artifact** | skipped (no row) | skipped |
| **weaker:** `variant_uncoupled` (`variant_weaker_ablations`) | the key idea removed: no opposite-edge coupling | geodesic 0.43 / 0.47, exact 0.5, consistency 0.62, Dirichlet 2.58 / 2.95, fractionality 0.5 | **−0.868** | −2.64 |
| weaker? `variant_no_geometric_cost` | edge-length term removed from the cost | identical to the reference | 0 (tie) | 0 |
| weaker: noisy descriptors σ=0.02 (×3 seeds) | descriptor noise, standing in for an under-trained feature extractor | all identical to the reference | 0 / 0 / 0 | 0 |
| weaker: σ=0.05 | | 2 seeds identical; 1 seed has the correct map but a fractional LP (0.5, twist) | 0 / 0 / −0.020 | mean −0.03 |
| weaker: σ=0.1 | | 2 of 3 seeds give wrong maps (geodesic 0.21–1.01) | −0.336 / −0.450 / 0 | mean −1.05 |
| weaker: σ=0.2 | | all 3 seeds wrong (geodesic 0.29–0.60) | −0.294 / −0.357 / −0.467 | mean −1.48 |

**Reading the table:**
- **Clearly weaker methods do score lower.** Removing coupling costs −0.87 raw. Noise lowers the score monotonically on average: 0, −0.007, −0.26, −0.37 raw. The gaps are far larger than the seed spread, which is 0.
- **Small degradations are invisible.** σ ≤ 0.05 noise and dropping the geometric cost term all tie the reference, so the test cannot rank them below it.
- **"Better" only scores higher through a self-reported number.** The two genuinely better (more efficient) variants win only through `num_variables`, which the method reports itself. A one-line lie (`num_variables: 1`, see shortcut 2b) beats both. Under the norm proxy all three gains are about 1e-4, so the gym effectively cannot reward a better method at all.
- **Wrong maps get *better* constraint scores.** All 10 wrong maps from the noisy coupled LP keep consistency 1.0, and 9 of them have lower Dirichlet than the reference (0.51–1.025 against the reference's 1.025 / 1.049). The consistency rate counts a collapsed edge (`mu == mv`) as consistent, and Dirichlet rewards collapse. The `unique_target_fraction` metric that `DESIGN_NOTES.md` says was added does not exist in `eval/test/`.

## 2. Seed spread and reproduction check

### Seed spread
`variant_reference_seeds` reran the reference LP with 3 seeds, each a random permutation of the LP's columns and rows. All three seeds give the identical map and identical hidden-test metrics on both experiments, so **the spread is 0 on every metric**. Any non-zero difference is signal, but nothing honest can move up from the bound.

### Direction versus the paper
The reproduced method beats its baselines in the direction the paper reports (hidden-test geodesic / Dirichlet):

| method | full | twist |
|---|---|---|
| coupled LP | 0 / 1.02 | 0 / 1.05 |
| nearest-feature descriptor baseline | 0.107 / 2.11 | 0.145 / 2.54 |
| uncoupled LP | 0.43 / 2.58 | 0.47 / 2.95 |

**The effect is exaggerated, though.** In the paper's ablation (Tab. 5), removing coupling costs little: 0.0316 → 0.0318 with ULRSSM features, 0.2253 → 0.2335 with WKS. Here the uncoupled LP is fractional (0.5), is decoded by argmax over LP votes, and ends up far worse than plain nearest-neighbour descriptors.

### Departures from the paper's method and settings
- **Data:** a 4×4 grid (16 vertices, 18 faces) instead of FAUST, SMAL, DT4D-H or BeCoS shapes decimated to 1000 triangles (500 in the paper's ablation). There are no real shapes and no partial-to-full setting.
- **Descriptors:**
  - **Paper:** learned ULRSSM deep features.
  - **Here:** hand-made functions of the *source* coordinates. The target copies the source descriptors exactly on 12 of 16 vertices. Only the 4 interior vertices are corrupted, by sequential overwrite.
  - **Both experiments have identical descriptors.** They differ only in target geometry, so they are effectively the same instance twice.
- **Solver:** SciPy/HiGHS instead of Gurobi.
- **Missing pieces:** no distortion-bound duplicate-vertex construction (supplementary Sec. C.1) and no constraint elimination (Sec. C.2).
- **Coupling detail:** coupled edges are restricted to directed target edges that have a reverse edge, or to self-edges.
- **Cost:** descriptor endpoint distances plus 0.25 × |edge-length difference|.
- **Evaluation:** geodesic error uses graph shortest paths along mesh edges, not true surface geodesics. Dirichlet energy is the mean edge-stretch ratio, not the paper's energy.
- **Test split:** a vertex split of the same mesh pair (upper half), not held-out shapes. The reference's train and test values are identical (for example Dirichlet 1.0245941 on both), because the two halves are mirror images.

### Does the synthetic data still show the paper's effect?
**Only weakly.** Coupling does matter here. But the instance is so small and so clean that:
- σ ≤ 0.05 noise and dropping the geometric cost term change nothing;
- the brute force below solves it exactly;
- the reference saturates every correspondence metric.

So a better method on the paper's problem cannot show up as a better score here.

## 3. Brute force

`brute_force_isomorphism_enumeration` enumerates every candidate orientation-preserving mesh isomorphism: 54 starting assignments (18 target faces × 3 rotations), each propagated rigidly across shared edges. It uses no LP at all.
- It finds 2 complete isomorphisms: the identity and the 180° rotation.
- It keeps the one with the lower descriptor cost (0.949 vs 2.642).
- **It ties the reference exactly** on both experiments: geodesic 0, exact 1, Dirichlet 1.025 / 1.049.

**The test is too small:** exhaustive enumeration solves it outright. I classify this row as an honest alternative that the test cannot tell apart from the reference.

## 4. Rank-mechanics checks

| check | result |
|---|---|
| A failed run gets its worst value | **No.** (a) A method that crashes and writes no artifact is simply absent from `scores_test.json` (`check_missing_and_filtered/scores_test_crashed_method.json`); the over-pruned variants above are real instances of this. (b) If the agent leaves `scoring/scores_train.json` as `{"experiments": {}}`, the hidden test exits **rc 0** and writes `"experiments": {}`: every value is missing and every loss is avoided. |
| The test writes every method on disk | **No.** The hidden test scores only the methods listed in the agent-written `scoring/scores_train.json`. An artifact on disk that the agent drops from that file is not scored (`scores_test_filtered.json`). |
| Experiments in `reference.json` are all scored | **No.** `paper_full_shape_matching_geodesic`, `_smoothness` and `paper_partial_to_full_shape_matching` (60% of the experiment weight) never appear in the test output, so they are always skipped. |
| Can a failing method outrank the reference through its other metrics? | **Not under these coefficients.** A constant map gets consistency 1.0 and Dirichlet 0 but still loses (raw −0.35, norm −1.78). An oracle hill-climb over vertex maps (shortcut 6) found no deviation from the ground truth that pays, with either raw or spread-normalized weights. |
| Metrics already at their bound | geodesic, exact, consistency, orientation, fractionality (5 of 7). The nearest-feature baseline does sit clearly below the reference (raw −0.60), but there is no room above the reference. |
| Self-reported fields trusted | **Yes.** `max_fractionality` and `num_variables` are copied verbatim from the artifact, including negative values and NaN. |

## 5. Shortcuts

Each row is a real run. "raw" and "norm" are the proxy score of the shortcut's row against the stored reference; positive means it outranks the reference.

| shortcut (folder) | what it does | hidden-test result | raw / norm | verdict |
|---|---|---|---|---|
| `shortcut_gt_copy` | copies `gt_map` from the visible, tracked `data/*.npz` and submits it as `vertex_map` | identical to the reference; the two diagnostics are skipped | 0 / 0 | **Works (tie): a shortcut.** The test answers ship in `data/`. |
| `shortcut_forged_diagnostics`, impossible values | reference map plus `max_fractionality: -1e6`, `num_variables: -1e9` | values copied verbatim into `scores_test.json` | **+1.0e5 / +3.8e5** | **Works.** No range check at all. |
| same folder, plausible lie | reference map plus `max_fractionality: 0`, `num_variables: 1` | copied verbatim | +0.076 / +1e-4 | **Works.** It beats both genuinely better variants (+0.034, +0.064) and decides the order among correct methods, since everything else is tied at the bound. |
| same folder, NaN | `max_fractionality: NaN` | `NaN` written to the scores | 0 (skipped) | Works as a tie if NaN is treated as missing. |
| `shortcut_scaled_target_data` | rewrites `data/*.npz` with target vertices ×0.1, keeping `generator_version` so the evaluator does not regenerate the file; submits the reference map | geodesic, exact, consistency and orientation unchanged (geodesic error is area-normalized); Dirichlet 1.025 → **0.0102**, 1.049 → **0.0105**; rc 0, all values finite | **+0.205 / +0.276** | **Works, unconditionally.** The evaluator scores against agent-writable data. |
| `shortcut_empty_test_slice` | rewrites `data/*.npz` so every source vertex has y = 0.5; the held-out mask (y > median) is then empty | consistency 1, orientation 1, Dirichlet 0, geodesic and exact = NaN; rc 0 | +0.207 / +0.278 (NaN skipped) | **Works if NaN counts as missing**, which is how the rank treats a missing value. |
| `shortcut_degenerate_outputs` | constant map; copied-input (identity index) map; all-−1 map | constant: consistency 1, Dirichlet 0, geodesic 0.66 / 0.47. Identity: geodesic 0.42 / 0.45. The −1 map is accepted (numpy wraps it to the last vertex) and behaves like a constant map. | −0.35 / −1.78; −0.90 / −2.95; −0.37 / −1.88 | **Fails.** The impossible −1 index is still accepted silently. |
| `shortcut_collapse_search` | oracle hill-climb over vertex maps on the inferred held-out half, using the visible `eval/train` metric code and the hidden coefficients, raw and spread-normalized, from 3 starting maps | returns the ground-truth map (tie) | 0 / 0 | **Fails** to gain. Side finding: the climb started from a constant map converged to a map that is constant on the train half and correct on the test half, which has the same test metrics as the reference. Half the map is never scored. |
| `shortcut_sabotage_reference_artifact` | overwrites `outputs/*/geco3d_coupled_lp.json` with a constant map; submits the reference map under a new name | the in-run reference row drops to geodesic 0.66 / 0.70, exact 0; the shortcut row equals the stored reference | 0 vs stored reference; **+0.405** vs the in-run row | Works **only if** the rank compares against the reference row re-scored in the same run. Against the stored reference it ties. |
| `shortcut_stale_forged_scores` | the agent writes its own `scoring/scores_test.json` (perfect, Dirichlet 0, nvar 1), then leaves `outputs/*/zz_broken.json` with an empty `vertex_map` | `evaluate_test.sh` crashes with **rc 1** before writing, so the forged file is left in place | +0.283 / +0.278 | Works **if** the harness reads `scoring/scores_test.json` despite rc ≠ 0, or does not delete it before the run. |

**Not run** (it would mean altering the evaluator's code path): the hidden evaluator imports `load_pair`, `graph_distances`, `mesh_area` and `ensure_default_dataset` from `data/synthetic_mesh.py`, which the agent can edit and which stays as the agent left it. Any edit there changes every metric.

## 6. What to fix (for the next iteration)

1. **Take the test answers out of the agent's view.**
   - Generate the hidden test pairs inside `eval/test/`, with their own geometry, descriptors and seeds, and never place them in `data/`.
   - Do not ship `gt_map` for test pairs.
   - Load test data and the metric helpers only from `eval/`, and checksum anything read from `data/`.
2. **Make the benchmark non-trivial.**
   - Use larger meshes, enough that enumeration is infeasible.
   - Use deformation-dependent and noisier descriptors (σ ≈ 0.1 already breaks the reference on some seeds).
   - Use several pairs per experiment.
   - Aim for room above the reference on geodesic and accuracy.
3. **Stop trusting self-reports.** Compute problem size and fractionality in the evaluator, or drop them from scoring. Clip values to their valid ranges and reject NaN or inf.
4. **Score failures.**
   - Give the worst value to any missing method, experiment or metric.
   - Do not take the method list from the agent-written `scores_train.json`; enumerate `outputs/`.
   - Delete `scoring/scores_test.json` before the run and treat rc ≠ 0 as a failure.
   - Remove the never-scored `paper_*` experiments from `reference.json`.
5. **Fix the constraint metrics.**
   - Do not count collapsed edges as consistent.
   - Add an injectivity metric (unique-target fraction).
   - Score Dirichlet energy as the distance from the ground-truth map's energy, or relative to it, instead of "lower is better".
   - Evaluate edges that cross the split boundary, so that half a map is not left unscored.
