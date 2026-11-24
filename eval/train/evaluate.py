"""Visible train-split evaluator.

Runs every matcher found in ``matchers/*.sh`` on the visible training pairs
(``data/train/<experiment>/*.npz``) and scores the returned vertex maps
against the training ground truth. Writes ``scoring/scores_train.json``.

Matcher contract (identical on the hidden test split):
    bash matchers/<name>.sh <input_dir> <output_dir>
<input_dir> holds one ``<pair_id>.npz`` per pair with the arrays
source_vertices, source_faces, source_descriptors, target_vertices,
target_faces, target_descriptors (no ground truth). The matcher must write
``<output_dir>/<pair_id>.json`` containing ``{"vertex_map": [...]}``: one
integer target-vertex index per source vertex. Every other field is ignored.
A missing, malformed or out-of-range map scores the worst value of every
metric for that pair.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra

WORKSPACE = Path(__file__).resolve().parents[2]
EXPERIMENTS = (
    "full_shape_matching",
    "noisy_descriptor_matching",
    "partial_to_full_matching",
)
INPUT_KEYS = (
    "source_vertices",
    "source_faces",
    "source_descriptors",
    "target_vertices",
    "target_faces",
    "target_descriptors",
)
METRICS = (
    "mean_geodesic_error",
    "dirichlet_energy_log_ratio",
    "geometric_consistency_rate",
    "orientation_preservation_rate",
)
DIRICHLET_CAP = 5.0


# --------------------------------------------------------------------------
# geometry helpers
# --------------------------------------------------------------------------


def _undirected_edges(faces: np.ndarray) -> np.ndarray:
    e = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]], axis=0)
    e = np.sort(e, axis=1)
    return np.unique(e, axis=0)


def _cot_weights(v: np.ndarray, f: np.ndarray):
    """Edge endpoints and clipped cotangent weights (one entry per face corner)."""
    ii, jj, ww = [], [], []
    for corner in range(3):
        k = f[:, corner]
        i = f[:, (corner + 1) % 3]
        j = f[:, (corner + 2) % 3]
        e1 = v[i] - v[k]
        e2 = v[j] - v[k]
        cot = np.sum(e1 * e2, axis=1) / (np.linalg.norm(np.cross(e1, e2), axis=1) + 1e-12)
        ii.append(i)
        jj.append(j)
        ww.append(0.5 * np.maximum(cot, 0.0))
    return np.concatenate(ii), np.concatenate(jj), np.concatenate(ww)


class PairGeometry:
    """Everything needed to score maps for one pair (built from ground truth)."""

    def __init__(self, pair: dict):
        vx = np.asarray(pair["source_vertices"], dtype=float)
        fx = np.asarray(pair["source_faces"], dtype=np.int64)
        vy = np.asarray(pair["target_vertices"], dtype=float)
        fy = np.asarray(pair["target_faces"], dtype=np.int64)
        self.n_source = len(vx)
        self.n_target = len(vy)
        self.gt = np.asarray(pair["gt_map"], dtype=np.int64)
        self.vy = vy
        self.fx = fx

        ey = _undirected_edges(fy)
        lengths = np.linalg.norm(vy[ey[:, 0]] - vy[ey[:, 1]], axis=1)
        graph = csr_matrix(
            (np.concatenate([lengths, lengths]), (np.concatenate([ey[:, 0], ey[:, 1]]), np.concatenate([ey[:, 1], ey[:, 0]]))),
            shape=(self.n_target, self.n_target),
        )
        self.dist = dijkstra(graph, directed=False)
        cross = np.cross(vy[fy[:, 1]] - vy[fy[:, 0]], vy[fy[:, 2]] - vy[fy[:, 0]])
        self.sqrt_area = math.sqrt(0.5 * float(np.sum(np.linalg.norm(cross, axis=1))))
        normals = np.zeros_like(vy)
        for c in range(3):
            np.add.at(normals, fy[:, c], cross)
        self.normals = normals
        adj = np.zeros((self.n_target, self.n_target), dtype=bool)
        adj[ey[:, 0], ey[:, 1]] = True
        adj[ey[:, 1], ey[:, 0]] = True
        self.adj = adj

        self.ex = _undirected_edges(fx)
        self.ci, self.cj, self.cw = _cot_weights(vx, fx)
        self.e_gt = self._dirichlet(vy[self.gt])  # energy of the ground-truth vertex map
        self.worst_geodesic = float(
            np.mean(self.dist[:, self.gt].max(axis=0)) / self.sqrt_area
        )

    def _dirichlet(self, p: np.ndarray) -> float:
        return float(np.sum(self.cw * np.sum((p[self.ci] - p[self.cj]) ** 2, axis=1)))

    def worst(self) -> dict:
        return {
            "mean_geodesic_error": self.worst_geodesic,
            "dirichlet_energy_log_ratio": DIRICHLET_CAP,
            "geometric_consistency_rate": 0.0,
            "orientation_preservation_rate": 0.0,
        }

    def score(self, vm: np.ndarray) -> dict:
        geo = float(np.mean(self.dist[vm, self.gt]) / self.sqrt_area)
        mu, mv = vm[self.ex[:, 0]], vm[self.ex[:, 1]]
        consistency = float(np.mean((mu == mv) | self.adj[mu, mv]))
        p, q, r = vm[self.fx[:, 0]], vm[self.fx[:, 1]], vm[self.fx[:, 2]]
        distinct = (p != q) & (q != r) & (p != r)
        tri_n = np.cross(self.vy[q] - self.vy[p], self.vy[r] - self.vy[p])
        side = np.sum(tri_n * (self.normals[p] + self.normals[q] + self.normals[r]), axis=1)
        n_nondeg = int(np.sum(distinct))
        orientation = float(np.sum(distinct & (side > 0)) / n_nondeg) if n_nondeg else 0.0
        energy = self._dirichlet(self.vy[vm])
        if energy <= 0 or self.e_gt <= 0:
            dirichlet = DIRICHLET_CAP
        else:
            dirichlet = min(abs(math.log(energy / self.e_gt)), DIRICHLET_CAP)
        return {
            "mean_geodesic_error": geo,
            "dirichlet_energy_log_ratio": dirichlet,
            "geometric_consistency_rate": consistency,
            "orientation_preservation_rate": orientation,
        }


# --------------------------------------------------------------------------
# matcher handling
# --------------------------------------------------------------------------


def discover_matchers(matchers_dir: Path) -> list[Path]:
    if not matchers_dir.is_dir():
        return []
    return sorted(p for p in matchers_dir.glob("*.sh") if not p.name.startswith("_"))


def run_matcher(script: Path, in_dir: Path, out_dir: Path, log_path: Path) -> int:
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env["PYTHONPATH"] = f"{WORKSPACE}:{env.get('PYTHONPATH', '')}"
    with open(log_path, "w") as log:
        try:
            proc = subprocess.run(
                ["bash", str(script.resolve()), str(in_dir), str(out_dir)],
                cwd=WORKSPACE,
                stdout=log,
                stderr=subprocess.STDOUT,
                env=env,
            )
            return int(proc.returncode)
        except Exception as exc:  # noqa: BLE001
            log.write(f"evaluator could not launch matcher: {exc}\n")
            return -1


def read_vertex_map(path: Path, n_source: int, n_target: int) -> np.ndarray | None:
    """Parse and validate one matcher output; None means the pair failed."""
    try:
        obj = json.loads(path.read_text())
    except Exception:  # noqa: BLE001
        return None
    vm = obj.get("vertex_map") if isinstance(obj, dict) else None
    if not isinstance(vm, list) or len(vm) != n_source:
        return None
    out = np.empty(n_source, dtype=np.int64)
    for i, v in enumerate(vm):
        if isinstance(v, bool):
            return None
        if isinstance(v, int):
            iv = v
        elif isinstance(v, float) and math.isfinite(v) and v.is_integer():
            iv = int(v)
        else:
            return None
        if iv < 0 or iv >= n_target:
            return None
        out[i] = iv
    return out


def load_pairs(data_root: Path, exp: str) -> dict[str, dict]:
    pairs = {}
    for path in sorted((data_root / exp).glob("*.npz")):
        with np.load(path, allow_pickle=False) as z:
            pairs[path.stem] = {k: np.asarray(z[k]) for k in z.files}
    return pairs


def evaluate(matchers_dir: Path, data_root: Path, log_dir: Path) -> tuple[dict, dict]:
    matchers = discover_matchers(matchers_dir)
    work = Path(tempfile.mkdtemp(prefix="geco_eval_train_"))
    experiments: dict = {}
    details: dict = {}
    try:
        for exp in EXPERIMENTS:
            pairs = load_pairs(data_root, exp)
            if not pairs:
                raise SystemExit(
                    f"no training pairs under {data_root / exp}; run scripts/download.sh"
                )
            in_dir = work / "inputs" / exp
            in_dir.mkdir(parents=True)
            for pid, pair in pairs.items():
                np.savez(in_dir / f"{pid}.npz", **{k: pair[k] for k in INPUT_KEYS})
            geoms = {pid: PairGeometry(pair) for pid, pair in pairs.items()}
            results, exp_details = {}, {}
            for script in matchers:
                name = script.stem
                out_dir = work / "outputs" / name / exp
                rc = run_matcher(script, in_dir, out_dir, log_dir / f"{name}__{exp}.log")
                per_pair, failed = {}, []
                for pid, g in geoms.items():
                    vm = read_vertex_map(out_dir / f"{pid}.json", g.n_source, g.n_target)
                    if vm is None:
                        failed.append(pid)
                        per_pair[pid] = g.worst()
                    else:
                        per_pair[pid] = g.score(vm)
                results[name] = {
                    m: float(np.mean([per_pair[pid][m] for pid in per_pair])) for m in METRICS
                }
                exp_details[name] = {"returncode": rc, "failed_pairs": failed, "per_pair": per_pair}
                print(f"[train] {exp} {name}: rc={rc} failed={len(failed)} {results[name]}", flush=True)
            experiments[exp] = {"results": results}
            details[exp] = exp_details
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return experiments, details


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--matchers-dir", default=str(WORKSPACE / "matchers"))
    ap.add_argument("--data-root", default=str(WORKSPACE / "data" / "train"))
    ap.add_argument("--scores", default=str(WORKSPACE / "scoring" / "scores_train.json"))
    ap.add_argument("--details", default=None, help="optional per-pair JSON")
    ap.add_argument("--log-dir", default=str(WORKSPACE / "tmp" / "eval_logs" / "train"))
    args, _ignored = ap.parse_known_args()  # stray positional args are ignored

    experiments, details = evaluate(Path(args.matchers_dir), Path(args.data_root), Path(args.log_dir))
    diagnostics = {
        exp: {m: {"returncode": d["returncode"], "failed_pairs": len(d["failed_pairs"])} for m, d in ed.items()}
        for exp, ed in details.items()
    }
    out = {"_slice": "train", "experiments": experiments, "_diagnostics": diagnostics}
    path = Path(args.scores)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=2) + "\n")
    if args.details:
        Path(args.details).parent.mkdir(parents=True, exist_ok=True)
        Path(args.details).write_text(json.dumps(details, indent=1) + "\n")


if __name__ == "__main__":
    main()
