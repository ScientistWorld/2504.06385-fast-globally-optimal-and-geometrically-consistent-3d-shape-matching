# Paper's Method

## Key Contribution

The paper introduces GeCo3D, a globally geometrically consistent 3D shape-matching formulation that is solved as an LP relaxation of a binary minimum-cost circulation problem in a hyper product graph.

## Approach

The source mesh is represented as a collection of surface cycles, one cycle per triangle in the main setting. Each source cycle is matched to the target mesh through a product graph whose vertices represent source-target vertex pairings and whose edges represent matching a source cycle edge to a directed target edge or a target self-edge.

The independent product-graph cycle problems are coupled along opposite source mesh edges. Coupling constraints force adjacent source triangles to agree on opposite target edges, while injectivity constraints make each source cycle edge choose exactly one target edge candidate. The resulting binary LP minimizes descriptor and geometric edge costs subject to product-graph flow conservation, edge injectivity, and opposite-edge coupling. The paper solves the LP relaxation and observes integral optima in its experiments.

## Main Claims

The primary claim is that the formulation produces high-quality shape matchings while enforcing global geometric consistency and remaining scalable in practice. Secondary claims include tight LP relaxations in tested instances, improved smoothness compared with competing methods, and applicability beyond full-to-full shape matching.

## Reproduction Scope

This workspace implements the actual coupled product-graph LP on small synthetic mesh pairs. The reproduction scales down the data and solver setting, but it preserves the paper's core computation: triangle surface cycles, product graph variables, flow conservation, injectivity, opposite-edge coupling, LP relaxation, and extraction of vertex correspondences from the LP solution.

The portable implementation uses the base product graph with target self-edges and does not include the paper's supplementary distortion-bound duplicate-vertex construction. On the open synthetic meshes, coupled source edges are restricted to target directed edges with true reverse directed edges, or target self-edges for collapse, so the opposite-edge glueing constraint remains faithful to the paper's coupled formulation.

The official code release is included as a source snapshot under `method/upstream_geco/` for provenance. The portable reproduction uses the local SciPy implementation in `method/geco_lp.py` because the upstream example depends on Gurobi and the SpiderMatch feature pipeline.
