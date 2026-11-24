# Paper's Method

## Key Contribution

GeCo3D (Roetzer & Bernard, ICCV 2025) casts globally geometrically consistent
3D shape matching as a binary minimum-cost circulation in a hyper product
graph and solves its LP relaxation, which is integral in the paper's
experiments.

## Approach

The source surface is represented as a collection of surface cycles, one per
triangle. Each cycle is matched to the target mesh in a product graph whose
vertices pair a cycle vertex with a target vertex and whose edges pair a cycle
edge with a directed target edge or a target self-edge (stretch/compression).
The LP has three constraint blocks:

- `P x = 0`: flow conservation in each product graph (each cycle becomes a
  closed walk on the target);
- `S x = 1`: every cycle edge is matched exactly once;
- `L x = 0`: the product edge matching source edge `(u, v)` to target edge
  `(y, y')` is glued to the product edge in the neighbouring cycle matching
  `(v, u)` to `(y', y)`. Source boundary edges stay uncoupled, which allows
  partial source shapes.

The cost of a product edge is `0.5 (||f_u - g_y|| + ||f_v - g_y'||)` with
per-vertex descriptors `f, g`. Any integral solution is a geometrically
consistent vertex map (adjacent source vertices go to equal or adjacent
target vertices).

## Reproduction in this workspace

`method/geco_lp.py` (reference matcher `matchers/geco3d_coupled_lp.sh`)
implements the formalism above with the paper's practical choices:

- coupling equalities resolved during construction (supp. C.2): each coupled
  pair of columns is merged into one, an equivalent LP with about half the
  variables;
- LP relaxation solved by HiGHS interior point with crossover. The paper used
  Gurobi, which is unavailable here. No time limit is set, and results are
  deterministic (checked by a repeat run);
- vertex map read from the solution as the target vertex with the largest LP
  mass among product edges at each source vertex. This is exact for integral
  solutions; a few closed-shape instances give fractional optima, which the
  paper did not observe on its data.

`matchers/uncoupled_cycle_lp.sh` is the paper's "no coupling" ablation
(supp. Tab. 5), the same LP without `L x = 0`.

## Departures from the paper

- Data: procedurally generated creatures (about 96 and 32 vertices, and 128
  before the partial cut), not FAUST/SMAL/DT4D-H/BeCoS decimated to about 1000
  triangles. Descriptors are synthetic noisy features standing in for the
  learned ULRSSM features, not the features themselves.
- Distortion bound (supp. C.1, `k = 2` duplicated product vertices) is not
  implemented. It would multiply the LP size by about 5×, which this CPU
  budget cannot afford. Instead, target meshes are about three times coarser
  than source meshes, so source edges rarely need to stretch over several
  target edges. At equal resolutions (tested during calibration, see
  `HARDENING.md`) the base formalism without the bound returns folded maps on
  closed shapes.
- Geodesic error uses shortest paths along target mesh edges. Dirichlet energy
  is scored relative to the ground-truth map's energy rather than as a raw
  value.

## Main Claims Tested

- Geometric consistency (coupling) improves correspondence accuracy and
  smoothness over descriptor-only matching and over the uncoupled ablation
  (Tab. 3/4/5), including in the partial-to-full setting (Tab. 7).
- Where the method falls short: with ambiguous, nearly symmetric descriptors
  the consistent optimum is often a folded (inside-out) map. The paper names
  inside-out flips as a limitation (Sec. 6, Fig. A.7). The
  `noisy_descriptor_matching` experiment measures this.
