# Overview

- **Paper ID:** 2504.06385
- **Title:** Fast Globally Optimal and Geometrically Consistent 3D Shape Matching
- **Domain:** Computer Vision / Geometry Processing
- **TL;DR:** GeCo3D casts geometrically consistent 3D mesh correspondence as a coupled product-graph LP that empirically solves tightly and produces smooth, neighbourhood-preserving maps.

## Short Summary

The paper addresses non-rigid 3D shape matching where correspondences should
preserve mesh neighbourhoods. It represents the source surface as triangle
cycles, matches each cycle to the target in a product graph, and couples
adjacent cycles through opposite-edge constraints. The optimisation is an LP
relaxation of a binary minimum-cost hypergraph circulation problem. The
reported results improve mean geodesic error and especially Dirichlet
smoothness across several shape-matching benchmarks.

## Key Results (paper)

- FAUST: mean geodesic error 0.027 and mean Dirichlet energy 0.46 (ULRSSM features).
- Across FAUST, SMAL, DT4D-H and BeCoS: best or tied-best geodesic error and lowest Dirichlet energy.
- Coupling helps for every feature type in the ablation (WKS 0.2335 → 0.2253, Diff3F 0.1105 → 0.0511, ULRSSM 0.0318 → 0.0316).
- Partial-to-full (SHREC'16 cuts): geodesic error 0.062, Dirichlet energy 0.444.

## This gym (hidden test, reference run)

| experiment | GeCo3D | uncoupled ablation | nearest descriptor |
|---|---|---|---|
| full, geodesic error | 0.0875 | 0.1293 | 0.1457 |
| noisy, geodesic error | 0.1850 | 0.2095 | 0.2454 |
| partial, geodesic error | 0.1007 | 0.1334 | 0.1529 |

GeCo3D is also the smoothest and most consistent map in every experiment. In
the noisy experiment it often returns folded maps (orientation preservation
0.64), and that is where the headroom lies.
