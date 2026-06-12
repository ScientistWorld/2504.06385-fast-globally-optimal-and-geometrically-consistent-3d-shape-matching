# Progress

## What Works

The workspace now contains a small-scale implementation of the paper's GeCo3D LP formulation. It builds product-graph variables for triangle surface cycles, enforces product-graph flow conservation, injectivity of source cycle edge assignments, and coupling of opposite source edges, then solves the LP relaxation with SciPy HiGHS.

The evaluation pipeline is separated from the method and reads JSON artifacts from `outputs/`.

## Results

No reproduction job has completed yet. A CPU smoke/reproduction job is prepared in `scripts/run.sh`.

The first CPU smoke job (`b62fe56c-4eb`) failed before running the method because Python could not import the workspace-local `data` package when executing a file inside `baseline/`. This has been fixed by adding package initializers and exporting `/home/user` on `PYTHONPATH` in all entrypoint scripts.

## Remaining

Run `scripts/reproduce.sh` in the compute container, inspect `scoring/scores.json`, and determine whether the coupled LP improves correspondence/geometric consistency over the descriptor-only and uncoupled baselines.

## Issues

The paper uses Gurobi and real remeshed shape datasets. This portable environment uses SciPy's LP solver and a small synthetic mesh benchmark to avoid licensing and large/gated data dependencies for the first reproducible core-claim test.

Resolved: job `b62fe56c-4eb` exposed an entrypoint import-path bug. No method results were produced in that run.

## Deviations from Paper

- **Datasets:** The paper evaluates on FAUST, SMAL, DT4D-H, BeCoS, and SHREC'16. This reproduction starts with a tracked synthetic triangular mesh pair with known correspondence because the original datasets and feature pipelines are large and/or involve external benchmark assets. The task remains nontrivial through descriptor ambiguity and geometric-consistency constraints.
- **Solver:** The paper uses Gurobi 10. This reproduction uses SciPy HiGHS for the same LP relaxation because Gurobi licensing is not guaranteed in the benchmark container.
- **Scale:** The paper uses meshes decimated to hundreds or thousands of triangles. This reproduction initially uses an 18-face mesh so the full coupled product-graph LP can be solved quickly in a CPU job.
