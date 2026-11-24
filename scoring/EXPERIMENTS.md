# Experiment Overview

All three experiments ask for a dense vertex-to-vertex correspondence between
two independently triangulated poses of a non-rigidly deforming, nearly
left/right-symmetric synthetic shape. They score correspondence accuracy
together with the quality of the map as a surface map: smoothness relative to
the true correspondence, preservation of mesh neighbourhoods, and absence of
inside-out (orientation-reversing) pieces. A method cannot gain on one of
these by giving up the others: collapsed, torn or folded maps lose on the
smoothness and orientation measures even when their neighbourhoods are
preserved. The hidden test pairs are new instances of the same distribution
as the visible training pairs, and the method is run on them at test time.

## full_shape_matching (weight 0.40)

Full-to-full matching with moderately noisy descriptors. Establishes whether a
method recovers an accurate, smooth, consistent correspondence when the
per-vertex evidence is informative but imperfect.

## noisy_descriptor_matching (weight 0.35)

The same task with much noisier and more strongly symmetric descriptors.
Establishes how well a method copes with ambiguous evidence, where locally
plausible but globally wrong (for example mirrored or folded) solutions
compete with the true one. The reference method is furthest from the bound
here.

## partial_to_full_matching (weight 0.25)

About a quarter of the source surface (a random cap) is removed while the
target stays complete. Establishes whether a method handles a source with a
boundary and matches it into the right region of a complete target.
