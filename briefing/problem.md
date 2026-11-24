# Problem Definition

## Research Question

Compute dense correspondences between two triangle surface meshes of the same
non-rigidly deformed object: every source vertex must be assigned a target
vertex. The meshes are triangulated independently (different vertex counts and
connectivity), carry noisy per-vertex descriptors, and the object is nearly
left/right symmetric, so descriptors alone are ambiguous. A good matcher must
use the surfaces' neighbourhood structure to resolve this.

## Why It Matters

Neighbourhood-preserving correspondences are needed for texture and
triangulation transfer, statistical shape modelling and deformation analysis:
any downstream use where a pointwise map must not tear, fold or flip the
surface.

## Setting in this benchmark

- Shapes: procedurally generated closed, genus-0 "creatures" (an elongated,
  bumpy, nearly symmetric body) in two different poses. Each pose articulates
  both ends of the body about joints, twists and bends it, adds a smooth
  random displacement and a random similarity transform, so a rigid alignment
  does not solve the task.
- Resolution: the source mesh has roughly three times as many vertices as the
  target mesh (about 96 vs 32), so the true correspondence is many-to-one.
- Descriptors: 8-dimensional per-vertex features that are only approximately
  equal at corresponding points (independent noise and a smooth drift on each
  mesh) and nearly symmetric under the creature's left/right reflection.
- Three settings: full-to-full matching, the same with much noisier and more
  symmetric descriptors, and partial-to-full matching where about a quarter of
  the source surface has been cut away.

## Success Criteria

Low ground-truth correspondence error, a map that is as smooth as the true
correspondence (neither collapsed nor torn), adjacent source vertices mapped to
equal or adjacent target vertices, and no inside-out (orientation-reversing)
pieces. The matcher may use the meshes and descriptors of the pair it is given;
it receives no ground truth and no initialisation.
