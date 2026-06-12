# Research Direction

## Research Problem

This benchmark concerns dense correspondence between triangular surface meshes under nonrigid deformation. The scientific goal is to improve shape matching while preserving local mesh neighborhoods and avoiding torn or inconsistent maps.

## Core Contribution Scope

Work should stay within geometry-aware discrete shape matching. Improvements should address how surface adjacency, edge compatibility, cycle/path consistency, or graph constraints are used to obtain better correspondences.

## Approach Scope

In-bounds changes include alternative cost functions, stronger or more efficient consistency constraints, improved LP/ILP relaxations, better extraction of vertex maps from discrete edge assignments, or other graph-based matching formulations that explicitly model mesh neighborhoods.

## Out of Bounds

- Pure descriptor nearest-neighbor methods that ignore mesh adjacency as the central mechanism.
- Learning a generic model to map source vertices to target vertices without an explicit geometric matching formulation.
- Changing the benchmark mesh, labels, or evaluation protocol to make the task easier.
- Using the ground-truth correspondence during inference or postprocessing.
