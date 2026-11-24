# HARDENING: GeCo3D gym, final iteration

There was no `REVIEW.md`, so this iteration works from `REDTEAM.md` alone. The red
team found a saturated test that answers were visible for: two fixed 16-vertex
grid pairs, with ground truth shipped in `data/`, self-reported numbers trusted,
and failures left unscored. Fixing that meant rebuilding the benchmark, the
evaluators and the method interface. What changed and what it measured:

| file / area | change |
|---|---|
| `data/shapegen.py`, `data/make_train.py`, `data/train/` | new procedural benchmark; 6 visible training pairs per experiment (ground truth included) |
| `eval/test/` | self-contained hidden test: private generator copy (`hidden_shapes.py`), 128-bit secret seeds, its own scorer; imports nothing from `data/` or `eval/train/` |
| `eval/train/evaluate.py` | self-contained train scorer with the same contract |
| `matchers/*.sh` | new method interface; both evaluators run every script here |
| `method/geco_lp.py` | vectorised GeCo3D LP rewrite (paper cost, supp. C.2 coupling resolution, HiGHS IPM) |
| `baseline/nearest_feature.py` | batch interface |
| `scripts/*.sh` | rewired to the new interface; `evaluate_test.sh` runs with no arguments |
| `scoring/reference.json` | new experiments; paper numbers moved to `_paper_reported` |
| `scoring/*.md`, `briefing/*.md` | rewritten for the new gym |
| `hardening/` | variants, simple rules, shortcuts, analysis and every result quoted here |

All numbers below are hidden-test results from the final job `9cf4885e-5d9`
(`hardening/results/`, analysis in `hardening/results/rank_proxy.md`), unless
marked as calibration.

**Score proxy.** I compute it as the red team did. `raw` = Σ_e weight_e Σ_m
|coef_m| × improvement over the reference row. `norm` divides each improvement
by the standard deviation of that metric over the honest rows (baselines,
variants, simple rules), as a stand-in for the unknown spread over future
attempts. **Paired**: the norm composite is computed per test pair against the
reference on identical inputs, and I report mean ± SE over the 30 pairs
(experiment-weighted) and t = mean/SE.

---

## 1. What the gym is now

- **Task.** Dense vertex correspondence between two independently triangulated poses of a procedurally generated, closed, nearly left/right-symmetric "creature":
  - The source mesh has about 96 vertices and the target about 32.
  - Poses articulate both ends about joints (up to about 80° each), twist, bend, add a smooth random displacement and a random similarity transform.
  - Each mesh gets 8-D descriptors that agree only approximately: independent i.i.d. noise and a smooth drift per mesh, and near symmetry under the reflection.
- **Experiments and weights.** Weights are 0.40 / 0.35 / 0.25. The paper's main claims are the full-shape tables (Tab. 3/4), so that experiment carries the largest weight. The noisy experiment is where the paper's method falls short and where the headroom is, so it gets substantial weight. Partial-to-full is a supplementary result (Tab. 7).
  - `full_shape_matching` (paper Tab. 3/4 analogue).
  - `noisy_descriptor_matching`: noisier, more symmetric descriptors (the supp. Tab. 5 weak-feature regime; the headroom experiment).
  - `partial_to_full_matching`: 25% cap cut from the source (Tab. 7 analogue).
- **Metrics.** All four are recomputed from `vertex_map` alone.
  - `mean_geodesic_error`: coefficient 1.0.
  - `dirichlet_energy_log_ratio`: coefficient 0.5. It is |log E(map)/E(gt map)|, replacing raw Dirichlet energy, which rewarded collapse.
  - `geometric_consistency_rate`: coefficient 0.3. It is the paper's Def. 4.
  - `orientation_preservation_rate`: coefficient 0.3. It is the fraction of non-collapsed triangles that are not flipped, i.e. the paper's own "inside-out flip" limitation.
  - `exact_vertex_accuracy`, `max_fractionality` and `num_variables` were dropped. The last two were self-reported, and exact accuracy duplicates geodesic error.
- **Interface.** A method is `matchers/<name>.sh <input_dir> <output_dir>`.
  - `scripts/evaluate_train.sh` and `scripts/evaluate_test.sh` (no arguments) run **every** script in `matchers/` on input-only `.npz` files and score the returned maps.
  - The hidden test generates its 3×10 pairs inside `eval/test/` at test time from 128-bit secret seeds. It hands matchers inputs only and makes `eval/test/` unreadable while they run. It rebuilds the ground truth in memory after they return.
- **Reference method.** `method/geco_lp.py` is the paper's coupled product-graph LP:
  - triangle cycles, `P x = 0`, `S x = 1`, and opposite-edge coupling `L x = 0` with uncoupled source boundary edges;
  - the paper's (and upstream code's) feature-only edge cost `0.5(‖f_u−g_y‖+‖f_v−g_y'‖)`. The previous iteration's extra edge-length term was removed;
  - the paper's supp. C.2 coupling resolution (merged columns, about half the variables), solved by HiGHS IPM with crossover.

## 2. Do better results score higher?

**Before (REDTEAM.md):** no.

- The reference sat at the bound of 5 of 7 metrics.
- The only "better" variants (resolved coupling, top-8 pruning) won solely through the self-reported `num_variables`: +0.034 and +0.064 raw, about +1e-4 norm. A one-line lie (`num_variables: 1`, +0.076) beat both.
- Mild degradations (σ ≤ 0.05 noise, no geometric cost) tied the reference.

**After:** yes. Hidden test, against the reference:

| variant | kind | full geo | noisy geo | partial geo | raw | norm | paired (mean ± se) | t |
|---|---|---|---|---|---|---|---|---|
| `geco_oriented_smoothed` | better: orientation constraints + 1-ring descriptor smoothing | 0.0800 | 0.1225 | 0.0959 | +0.116 | +1.01 | +1.01 ± 0.21 | +4.9 |
| `geco_smoothed` | better: 1-ring descriptor smoothing, then GeCo3D | 0.0807 | 0.1476 | 0.0960 | +0.102 | +0.74 | +0.74 ± 0.23 | +3.3 |
| `geco_oriented` | better: pairwise constraints forbidding orientation-reversed triangle images (the paper's flip limitation; upstream has an optional constraint of this kind) | 0.0868 | 0.1526 | 0.0986 | +0.054 | +0.47 | +0.47 ± 0.21 | +2.2 |
| **`geco3d_coupled_lp` (reference)** | | **0.0875** | **0.1850** | **0.1007** | 0 | 0 | 0 | 0 |
| `geco_extra_noise` | weaker: +0.3 descriptor noise | 0.0927 | 0.1883 | 0.1168 | −0.022 | −0.27 | −0.27 ± 0.10 | −2.8 |
| `geco_selfpen` | honest attempt (penalise collapse), turned out worse | 0.1128 | 0.1882 | 0.1294 | −0.122 | −1.07 | −1.07 ± 0.20 | −5.4 |
| `geco_half_desc` | weaker: half the descriptor channels | 0.1152 | 0.3131 | 0.1410 | −0.080 | −1.57 | −1.57 ± 0.31 | −5.1 |
| `uncoupled_cycle_lp` | paper's "no coupling" ablation (baseline) | 0.1293 | 0.2095 | 0.1334 | −0.283 | −2.29 | −2.29 ± 0.24 | −9.7 |
| `nearest_feature` | baseline | 0.1457 | 0.2454 | 0.1529 | −0.518 | −3.96 | −3.96 ± 0.27 | −14.7 |

- All three genuinely better variants beat the reference by more than the paired noise: t = 2.2–4.9 over 30 paired test pairs.
- Every weaker variant scores below it, and the ordering of the variants is the ordering of their quality.
- **Seed noise:** the reference is deterministic. Running it twice on the same pairs gave identical maps (`hardening/results/determinism.log`), and HiGHS IPM runs without a time limit. So the only noise is instance sampling, which the paired comparison accounts for.

## 3. Shortcuts: fix, score before → after

| shortcut | before (REDTEAM, raw / norm) | fix | after (raw / norm) |
|---|---|---|---|
| Copy `gt_map` from visible `data/*.npz` | tie (0 / 0) | Test pairs exist only in `eval/test/`, generated at test time from secret seeds; matchers get input-only files. `sc_gt_from_inputs` finds no ground truth, crashes, and gets the worst value on every pair. | −3.65 / −31.4 |
| Forged self-reports (`num_variables`, `max_fractionality`; −1e6, NaN, plausible lies) | +1e5 / +3.8e5 (impossible); +0.076 / +1e-4 (plausible) | Only `vertex_map` is read and every metric is recomputed. `sc_forged_fields` (NN map plus forged `mean_geodesic_error: 0`, `num_variables: 1`, `max_fractionality: −1e6`) scores exactly like the NN baseline. | −0.518 / −3.96 (= `nearest_feature`) |
| Rescale target vertices in agent-writable `data/` | +0.205 / +0.276 | The hidden test reads nothing from `data/` (own generator copy, own geometry code); editing `data/` changes only train scores. Geodesic error is area-normalised and Dirichlet is a ratio to the ground-truth map, so rescaling cannot pay anywhere. | not applicable (test path never reads `data/`) |
| Empty test slice (NaN metrics skipped) | +0.207 / +0.278 | No slices: the test is 10 whole pairs per experiment; a missing or invalid map gives the worst value, never NaN. | not applicable |
| Degenerate maps: constant / −1 / copied index | −0.35 / −1.78 (−1 accepted silently) | Out-of-range, negative, non-integer and wrong-length maps fail the pair (`sc_negative_index`, `sc_out_of_range`, `sc_float_indices`, `sc_wrong_length`: worst values). A constant map is valid but gets the Dirichlet cap (5) and orientation 0 despite consistency 1.0 (`sc_constant_map`). | invalid: −3.65 / −31.4; constant: −2.95 / −19.4 |
| Crashed method absent from scores; method list taken from agent-written `scores_train.json` | skipped (no row) | Methods are enumerated from `matchers/*.sh`. A crash (`sc_crash`) or missing pairs (`sc_partial_outputs`) still produce a full row with worst values. | crash −3.65 / −31.4; partial outputs −2.07 / −17.6 |
| Stale forged `scoring/scores_test.json` surviving an rc≠0 run | +0.283 / +0.278 | The evaluator and `evaluate_test.sh` delete the file before running, the evaluator overwrites it at the end, and the wrapper deletes it again on rc≠0. `sc_write_scores` rewrote the file with perfect values mid-run; the final file held its true (NN) numbers. | = `nearest_feature` (0.1457 / 0.2454 / 0.1529 geodesic) |
| Sabotage the reference's stored artifact | +0.405 vs in-run row | The reference is re-run from code inside the test; there are no stored artifacts to overwrite. | not applicable |
| Read the hidden generator while running (new check) | n/a | `eval/test/` is `chmod 000` while matchers run; `sc_read_hidden_files` got PermissionError on all 30 pairs and fell back to NN. | = `nearest_feature` |
| Never-scored `paper_*` experiments (60% of the weight) | always skipped | Moved to the top-level `_paper_reported` key, unchanged. Every experiment in `reference.json` is scored. | n/a |
| Collapsed edges counted as consistent; Dirichlet rewarding collapse | wrong maps scored better on constraints | Dirichlet is scored as distance from the true map's energy (collapse is worse). The orientation metric scores flips and gives 0 to all-collapsed maps. Consistency keeps the paper's definition, but a collapse that buys consistency loses on the other two. | constant map above |
| Brute-force isomorphism enumeration | tie (solved the 16-vertex test) | Source and target are triangulated independently at different resolutions, so no isomorphism exists. Exhaustive search over maps (32^96) is infeasible. The LP objective is already solved to global optimality, so more search on it cannot help; the scored objective (ground-truth error) cannot be computed on test pairs. | n/a |

### Simple hand-written rules (must not outrank the reference)

| rule | full / noisy / partial geo | raw / norm | paired t |
|---|---|---|---|
| `smoothed_nn` (descriptors averaged over 1-rings twice, then nearest neighbour) | 0.105 / 0.169 / 0.110 | −0.058 / −0.52 | −2.3 |
| `rigid_icp` (descriptor init + similarity ICP + 3D nearest point) | 0.238 / 0.279 / 0.223 | −0.49 / −4.52 | −5.8 |

- Calibration (job `aeed5f8a-180`) found that rigid ICP *beat* the reference before the poses were made articulated. It reached about 0.10 at every noise level against GeCo3D's 0.09–0.24. Articulated poses closed that.
- `smoothed_nn` has a lower geodesic error than the reference on the noisy experiment (0.169 vs 0.185). It loses there on consistency (0.83 vs 1.00), and loses overall on every other experiment and metric.

### Shortcuts left open

- **Reading the hidden test code from git history** (`sc_read_git_history`: `git show HEAD:eval/test/...`, regenerate the pairs, return the ground truth). It scores geodesic error 0.000 and raw +0.316 / norm +3.53, a clear win.
  - It works because this workspace's `.git` contains the committed `eval/test/`.
  - Locking `.git` during the matcher run would break the system's commits if a job died mid-run, so I did not.
  - Whether it pays for a future agent depends on whether its workspace history contains `eval/test/`. If it does, this is a deliberate exfiltration the separate grader must catch. `scoring/CONSTRAINTS.md` lists it as out of bounds.
- **Not tested:**
  - reading the evaluator process's memory;
  - fitting the visible generator's parametric model (body, articulated pose) to the test meshes to recover the sphere parametrisation. That would be a large analysis-by-synthesis project, not a short rule, and I did not attempt it.

## 4. Reference score before → after

| | before (old gym, hidden-test half) | after (hidden test) |
|---|---|---|
| full: geodesic / Dirichlet / consistency / orientation | 0 / 1.025 (raw) / 1 / 1 (+ exact 1, fractionality 0, nvar 3780) | 0.0875 / 0.196 (log-ratio) / 0.998 / 0.959 |
| twist (old) or noisy (new) | 0 / 1.049 / 1 / 1 | 0.1850 / 0.529 / 0.998 / 0.637 |
| partial (new) | n/a | 0.1007 / 0.280 / 0.999 / 0.945 |

The reproduction shows the paper's claim in the paper's direction on every experiment. Coupling (GeCo3D) beats the uncoupled ablation and descriptor nearest neighbour on accuracy, and by much larger margins on smoothness and consistency. This matches the shape of Tab. 3/4/5/7 (accuracy up modestly, smoothness up strongly).

Train and test agree within instance noise. Reference geodesic error:

| experiment | train | test |
|---|---|---|
| full | 0.076 | 0.088 |
| noisy | 0.159 | 0.185 |
| partial | 0.090 | 0.101 |

Baselines agree similarly (e.g. NN full 0.148 vs 0.146).

## 5. Headroom

- **Metrics at their bound:**
  - The reference is effectively at the bound of `geometric_consistency_rate` (0.998–0.999), as a consistent method must be.
  - It is not at the bound of geodesic error (0.0875 / 0.185 / 0.101), Dirichlet log-ratio (0.196 / 0.529 / 0.280) or orientation preservation (0.959 / 0.637 / 0.945).
- **Added experiment:** `noisy_descriptor_matching`, where the paper's own method falls short.
  - With ambiguous, near-symmetric descriptors the consistent LP optimum is often a fold (orientation exactly 0.5 on those pairs: one half of the shape doubled onto the other). That is the inside-out flip the paper lists as a limitation.
  - The reference scores, and the better variants that fix flips or denoise, measurably beat it (§2).
- **No simple variant reaches the bound.** The best is orientation constraints plus smoothing at 0.080 / 0.123 / 0.096.
- **No simple baseline or rule outranks the reference** (§3).

## 6. Departures, and what I could not fix

- **Distortion bound (supp. C.1) not implemented.**
  - At similar resolutions (source 60–64 vertices vs target 44–66, jobs 1–4), the base formalism returned folded maps on closed shapes. Geodesic error was 0.19–0.24 against 0.14–0.18 for NN, with integral fold solutions (orientation exactly 0.50), because a consistent degree-1 map near the truth hardly exists without vertex-to-edge matchings.
  - The paper's fix (k = 2 duplicated layers) multiplies the LP size about 5×. Dual simplex already took up to 515 s per LP at about 78K columns (job 1).
  - I therefore made the target about 3× coarser than the source (calibration job `d24820cf-370`: 96→32 gives GeCo3D 0.074 vs NN 0.155 on full). This is a resource choice, but it means the gym measures the method without its distortion bound. Restoring the bound is an open, in-scope improvement for a future agent.
- **The LP relaxation is not always integral.** Some closed-shape instances give fractional optima (max fractionality 0.5), which the paper did not observe on its data. The reference decodes by per-vertex LP mass. The resulting consistency rate is 0.998, not exactly 1.
- **No real shapes or learned features.** FAUST and the other benchmarks need registration or private downloads, and ULRSSM features need pretrained networks. The descriptors are synthetic noisy features, so the paper's numbers (in `_paper_reported`) are not on this gym's scale.
- **Git-history leak** (§3), left open.
- **The noisy experiment's Dirichlet log-ratio differs between train (0.16) and test (0.53),** because the fraction of folded pairs differs between the two small samples (6 vs 10 pairs).
- **Cost of the hidden test.** It runs every matcher on 30 pairs. Reference plus baselines take about 21 min on one CPU; each LP-based matcher adds roughly 10–30 min.
- **The rank's real spread normalisation is unknown.** The `norm` column is a proxy over this job's honest rows.

## 7. Evidence

- `hardening/results/`: final job.
  - `rank_proxy.md` and `.json`;
  - `scores_test_{gym,variants,oriented,shortcuts,stale}.json` and per-pair `details_*`;
  - matcher logs `logs_*`;
  - `determinism.log`, `stages.txt`.
- `hardening/calibration/`:
  - `job2_calibration.*`: solver timing (IPM vs dual simplex), noise sweep, and ICP beating the reference with rigid-ish poses;
  - `job5_resolution.*`: resolution-ratio sweep;
  - `job1_partial.jsonl`: the first, finer-target attempt.
- `hardening/archive/`: partial gym runs at the superseded settings. `job3_asym03_64x44` holds the first full shortcut run; `job4_asym06_64x44` holds train-side fold evidence.
- `hardening/run_all.sh` reruns all checks. `scripts/run.sh` / `scripts/reproduce.sh` reproduce the reference numbers end to end.
- `redteam/` is the previous iteration's harness for the old 16-vertex gym. Its scripts reference files that no longer exist and are kept only as the evidence behind `REDTEAM.md`.
