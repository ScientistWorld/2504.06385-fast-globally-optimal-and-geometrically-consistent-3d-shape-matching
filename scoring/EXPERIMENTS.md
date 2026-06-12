# Experiment Overview

## synthetic_full_shape_matching

This experiment tests dense full-to-full shape correspondence on a small fixed triangular mesh pair with known ground truth. It is designed to verify the central scientific claim in a portable setting: the predicted map should have low correspondence error while preserving local neighborhoods and producing a smooth surface deformation.

The experiment also includes simple comparison methods so future agents can tell whether an improvement is due to genuine geometric matching behavior rather than descriptor-only vertex assignment.

## synthetic_twist_shape_matching

This experiment repeats the dense correspondence test on a second synthetic mesh pair with a different smooth deformation and descriptor ambiguity pattern. It is intended to check whether improvements transfer beyond a single fixed instance while preserving the same success criteria.
