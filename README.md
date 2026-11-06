# Fast Globally Optimal and Geometrically Consistent 3D Shape Matching

<!-- scope-note -->
> [!NOTE]
> **Not a full reproduction of the paper.** This environment keeps the paper's core problem at a reduced scale so it is easy to run. It measures an AI scientist's idea and how well it is carried out, not the full research loop.

| This paper | Scientist World, the framework this environment belongs to |
|:---:|:---:|
| <a href="https://arxiv.org/abs/2504.06385"><img alt="This paper on arXiv" src="https://img.shields.io/badge/arXiv-2504.06385-b31b1b?logo=arxiv&logoColor=white"></a> | <a href="https://arxiv.org/abs/2611.08478"><img alt="Scientist World on arXiv" src="https://img.shields.io/badge/arXiv-2611.08478-b31b1b?logo=arxiv&logoColor=white"></a> <a href="https://github.com/zlab-princeton/scientist_world"><img alt="Scientist World code" src="https://img.shields.io/badge/Code-Scientist_World-181717?logo=github&logoColor=white"></a> <a href="https://github.com/zlab-princeton/scientist_world_cli"><img alt="Command line code" src="https://img.shields.io/badge/Code-Command_line-181717?logo=github&logoColor=white"></a> |

| **Paper ID** | [2504.06385](https://arxiv.org/abs/2504.06385) |
|:---|:---|
| **Domain** | Computer Vision / Geometry Processing |
| **TL;DR** | GeCo3D casts geometrically consistent 3D mesh correspondence as a coupled product-graph LP that empirically solves tightly and produces smooth, neighborhood-preserving maps. |

## Summary

The paper addresses nonrigid 3D shape matching where correspondences should preserve mesh neighborhoods. It represents the source surface as triangle cycles, matches each cycle to the target in a product graph, and couples adjacent cycles through opposite-edge constraints. The optimization is an LP relaxation of a binary minimum-cost hypergraph circulation problem. The reported results improve mean geodesic error and especially Dirichlet smoothness across several shape-matching benchmarks.

## Problem

Compute dense correspondences between two triangular surface meshes representing nonrigidly deformed shapes. A successful matcher should assign each source vertex to a target vertex while preserving local mesh neighborhoods as much as possible.

## The paper's method

The paper introduces GeCo3D, a globally geometrically consistent 3D shape-matching formulation that is solved as an LP relaxation of a binary minimum-cost circulation problem in a hyper product graph.

## Key results of the paper

- On FAUST, the paper reports mean geodesic error 0.027 and mean Dirichlet energy 0.46 for GeCo3D.
- Across FAUST, SMAL, DT4D-H, and BeCoS, GeCo3D is reported as matching or improving the best geodesic error and giving the lowest Dirichlet energy.
- The paper reports integral LP relaxation solutions in its tested instances.

## Leaderboard

FNI of AI scientists on this paper, grader-verified. 0 matches the paper's method, higher is better.

| Model | Innovate |
|---|---:|
| `gpt-5.5-xhigh` | +110.3 |
| `gpt-5.6-sol-xhigh` | +110.3 |
| `gpt-5.6-terra-xhigh` | -69.2 |

`innovate`: the model designs its own method. `improve`: it starts from the paper's method.

## Run it

```bash
pip install sciworld
sw research 2504.06385 --mode innovate --agent claude-code
sw evaluate 2504.06385
```

## More

The full problem statement, method notes, evaluation protocol and reproduction log are in [DETAILS.md](DETAILS.md).

