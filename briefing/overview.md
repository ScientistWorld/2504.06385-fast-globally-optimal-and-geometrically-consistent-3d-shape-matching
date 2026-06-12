# Overview

- **Paper ID:** 2504.06385
- **Title:** Fast Globally Optimal and Geometrically Consistent 3D Shape Matching
- **Domain:** Computer Vision / Geometry Processing
- **TL;DR:** GeCo3D casts geometrically consistent 3D mesh correspondence as a coupled product-graph LP that empirically solves tightly and produces smooth, neighborhood-preserving maps.

## Short Summary

The paper addresses nonrigid 3D shape matching where correspondences should preserve mesh neighborhoods. It represents the source surface as triangle cycles, matches each cycle to the target in a product graph, and couples adjacent cycles through opposite-edge constraints. The optimization is an LP relaxation of a binary minimum-cost hypergraph circulation problem. The reported results improve mean geodesic error and especially Dirichlet smoothness across several shape-matching benchmarks.

## Key Results

- On FAUST, the paper reports mean geodesic error 0.027 and mean Dirichlet energy 0.46 for GeCo3D.
- Across FAUST, SMAL, DT4D-H, and BeCoS, GeCo3D is reported as matching or improving the best geodesic error and giving the lowest Dirichlet energy.
- The paper reports integral LP relaxation solutions in its tested instances.
