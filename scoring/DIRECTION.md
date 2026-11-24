# Research Direction

## Research Problem

Dense correspondence between triangle meshes of a non-rigidly deforming shape
under noisy, ambiguous (nearly symmetric) per-vertex evidence. The goal is an
accurate correspondence that is also a good surface map: smooth, neighbourhood
preserving and free of inside-out flips.

## Core Contribution Scope

Improvements to how surface structure is used to turn noisy per-vertex
evidence into a consistent map: matching formulations, constraints,
relaxations and their solution or decoding, cost design, and handling of
ambiguity (symmetry, folds), partiality and resolution differences.

## Approach Scope

In bounds: discrete or continuous optimisation over correspondences, graph or
product-graph formulations, stronger consistency or orientation constraints,
better use of the given descriptors (filtering, learning on the training pairs),
intrinsic geometric features computed from the meshes, multi-stage or
refinement pipelines.

## Out of Bounds

- Reading ground truth or test-instance generators (`eval/test/`, git history).
- Changing the data, evaluators or matcher contract.
- Methods whose only gain is on one metric at the cost of the task, such as
  collapsing maps to raise consistency. These are scored down by the other
  metrics.
