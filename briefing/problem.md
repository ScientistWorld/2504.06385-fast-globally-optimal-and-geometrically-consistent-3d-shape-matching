# Problem Definition

## Research Question

Compute dense correspondences between two triangular surface meshes representing nonrigidly deformed shapes. A successful matcher should assign each source vertex to a target vertex while preserving local mesh neighborhoods as much as possible.

## Why It Matters

Neighborhood-preserving correspondences are needed for texture transfer, triangulation transfer, statistical shape modeling, deformation analysis, and any downstream task where a pointwise map must not tear or scramble the surface.

## Success Criteria

A good solution has low ground-truth correspondence error, low deformation/smoothness energy, and high geometric consistency: adjacent source vertices should map to equal or adjacent target vertices. The method should solve the matching problem without relying on a hand-provided initialization.
