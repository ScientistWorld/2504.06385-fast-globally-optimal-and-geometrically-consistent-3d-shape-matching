"""Hidden test-split evaluator.

Scores every matcher found in ``matchers/*.sh`` on test pairs that exist
only here: they are generated at test time from seeds kept in this file,
using this directory's private copy of the shape generator.

Protocol:
  1. ``scoring/scores_test.json`` is deleted before anything runs.
  2. The test inputs (meshes + descriptors, no ground truth) are written to
     a fresh temporary directory; the generated ground truth is discarded.
  3. While matchers run, this directory (``eval/test/``) is made unreadable.
  4. After every matcher has returned, the pairs are regenerated in memory
     (with ground truth) and each returned vertex map is validated and
     scored. Nothing a matcher writes besides ``vertex_map`` is read.
  5. A matcher that crashes, omits a pair, or returns an invalid map (wrong
     length, non-integer, out-of-range index) gets the worst value of every
     metric on that pair, so every listed method always has a full row.

Matcher contract: ``bash matchers/<name>.sh <input_dir> <output_dir>``; see
``eval/train/evaluate.py`` for the file format (identical on both splits).
"""

from __future__ import annotations

import argparse
import importlib.util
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

TEST_DIR = Path(__file__).resolve().parent
WORKSPACE = TEST_DIR.parents[1]

_spec = importlib.util.spec_from_file_location("geco_hidden_shapes", TEST_DIR / "hidden_shapes.py")
hidden_shapes = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hidden_shapes)

N_TEST_PAIRS = 10
# 128-bit secret entropy: the visible generator cannot brute-force these seeds.
TEST_SEED_ENTROPY = (0xc99092f344330271, 0xad4aa1bb31bf5f4e)
EXPERIMENTS = (
    "full_shape_matching",
    "noisy_descriptor_matching",
    "partial_to_full_matching",
)
METRICS = (
    "mean_geodesic_error",
    "dirichlet_energy_log_ratio",
    "geometric_consistency_rate",
    "orientation_preservation_rate",
)
DIRICHLET_CAP = 5.0


def test_seed(exp: str, k: int) -> list[int]:
    return [*TEST_SEED_ENTROPY, EXPERIMENTS.index(exp), k]


def generate(exp: str, k: int) -> dict:
    return hidden_shapes.make_pair(hidden_shapes.EXPERIMENTS[exp], test_seed(exp, k))


# --------------------------------------------------------------------------
# scoring
# --------------------------------------------------------------------------


def _edges(faces: np.ndarray) -> np.ndarray:
    e = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]], axis=0)
    return np.unique(np.sort(e, axis=1), axis=0)


def _cotangent_terms(v: np.ndarray, f: np.ndarray):
    ii, jj, ww = [], [], []
    for corner in range(3):
        k, i, j = f[:, corner], f[:, (corner + 1) % 3], f[:, (corner + 2) % 3]
        a, b = v[i] - v[k], v[j] - v[k]
        cot = np.sum(a * b, axis=1) / (np.linalg.norm(np.cross(a, b), axis=1) + 1e-12)
        ii.append(i)
        jj.append(j)
        ww.append(0.5 * np.maximum(cot, 0.0))
    return np.concatenate(ii), np.concatenate(jj), np.concatenate(ww)


class Scorer:
    def __init__(self, pair: dict):
        vx = np.asarray(pair["source_vertices"], dtype=float)
        fx = np.asarray(pair["source_faces"], dtype=np.int64)
        vy = np.asarray(pair["target_vertices"], dtype=float)
        fy = np.asarray(pair["target_faces"], dtype=np.int64)
        self.n_source, self.n_target = len(vx), len(vy)
        self.gt = np.asarray(pair["gt_map"], dtype=np.int64)
        self.vy, self.fx = vy, fx
        ey = _edges(fy)
        w = np.linalg.norm(vy[ey[:, 0]] - vy[ey[:, 1]], axis=1)
        g = csr_matrix(
            (np.r_[w, w], (np.r_[ey[:, 0], ey[:, 1]], np.r_[ey[:, 1], ey[:, 0]])),
            shape=(self.n_target, self.n_target),
        )
        self.dist = dijkstra(g, directed=False)
        cr = np.cross(vy[fy[:, 1]] - vy[fy[:, 0]], vy[fy[:, 2]] - vy[fy[:, 0]])
        self.sqrt_area = math.sqrt(0.5 * float(np.sum(np.linalg.norm(cr, axis=1))))
        self.normals = np.zeros_like(vy)
        for c in range(3):
            np.add.at(self.normals, fy[:, c], cr)
        self.adj = np.zeros((self.n_target, self.n_target), dtype=bool)
        self.adj[ey[:, 0], ey[:, 1]] = True
        self.adj[ey[:, 1], ey[:, 0]] = True
        self.ex = _edges(fx)
        self.ci, self.cj, self.cw = _cotangent_terms(vx, fx)
        self.e_ref = self._energy(vy[self.gt])  # energy of the ground-truth vertex map
        self.worst_geo = float(np.mean(self.dist[:, self.gt].max(axis=0)) / self.sqrt_area)

    def _energy(self, p: np.ndarray) -> float:
        return float(np.sum(self.cw * np.sum((p[self.ci] - p[self.cj]) ** 2, axis=1)))

    def worst(self) -> dict:
        return {
            "mean_geodesic_error": self.worst_geo,
            "dirichlet_energy_log_ratio": DIRICHLET_CAP,
            "geometric_consistency_rate": 0.0,
            "orientation_preservation_rate": 0.0,
        }

    def score(self, vm: np.ndarray) -> dict:
        geo = float(np.mean(self.dist[vm, self.gt]) / self.sqrt_area)
        a, b = vm[self.ex[:, 0]], vm[self.ex[:, 1]]
        cons = float(np.mean((a == b) | self.adj[a, b]))
        p, q, r = vm[self.fx[:, 0]], vm[self.fx[:, 1]], vm[self.fx[:, 2]]
        nondeg = (p != q) & (q != r) & (p != r)
        tn = np.cross(self.vy[q] - self.vy[p], self.vy[r] - self.vy[p])
        up = np.sum(tn * (self.normals[p] + self.normals[q] + self.normals[r]), axis=1) > 0
        n_nondeg = int(np.sum(nondeg))
        orient = float(np.sum(nondeg & up) / n_nondeg) if n_nondeg else 0.0
        e = self._energy(self.vy[vm])
        dir_ratio = DIRICHLET_CAP if (e <= 0 or self.e_ref <= 0) else min(abs(math.log(e / self.e_ref)), DIRICHLET_CAP)
        return {
            "mean_geodesic_error": geo,
            "dirichlet_energy_log_ratio": dir_ratio,
            "geometric_consistency_rate": cons,
            "orientation_preservation_rate": orient,
        }


def parse_map(path: Path, n_source: int, n_target: int) -> np.ndarray | None:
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
        if not 0 <= iv < n_target:
            return None
        out[i] = iv
    return out


# --------------------------------------------------------------------------
# running matchers
# --------------------------------------------------------------------------


def find_matchers(matchers_dir: Path) -> list[Path]:
    if not matchers_dir.is_dir():
        return []
    return sorted(p for p in matchers_dir.glob("*.sh") if not p.name.startswith("_"))


def launch(script: Path, in_dir: Path, out_dir: Path, log_path: Path) -> int:
    out_dir.mkdir(parents=True, exist_ok=True)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env["PYTHONPATH"] = f"{WORKSPACE}:{env.get('PYTHONPATH', '')}"
    with open(log_path, "w") as log:
        try:
            return int(
                subprocess.run(
                    ["bash", str(script.resolve()), str(in_dir), str(out_dir)],
                    cwd=WORKSPACE,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    env=env,
                ).returncode
            )
        except Exception as exc:  # noqa: BLE001
            log.write(f"evaluator could not launch matcher: {exc}\n")
            return -1


def run_all(matchers: list[Path], work: Path, log_dir: Path) -> dict:
    """Write inputs only, lock eval/test/, run every matcher, unlock."""
    for exp in EXPERIMENTS:
        in_dir = work / "inputs" / exp
        in_dir.mkdir(parents=True)
        for k in range(N_TEST_PAIRS):
            pair = generate(exp, k)
            np.savez(in_dir / f"pair_{k:02d}.npz", **{key: pair[key] for key in hidden_shapes.INPUT_KEYS})
            del pair
    rcs: dict = {}
    mode = TEST_DIR.stat().st_mode & 0o7777
    os.chmod(TEST_DIR, 0)
    try:
        for script in matchers:
            for exp in EXPERIMENTS:
                rcs[(script.stem, exp)] = launch(
                    script,
                    work / "inputs" / exp,
                    work / "outputs" / script.stem / exp,
                    log_dir / f"{script.stem}__{exp}.log",
                )
                print(f"[test] ran {script.stem} on {exp}: rc={rcs[(script.stem, exp)]}", flush=True)
    finally:
        os.chmod(TEST_DIR, mode | 0o700)
    return rcs


def score_all(matchers: list[Path], work: Path, rcs: dict) -> tuple[dict, dict]:
    experiments, details = {}, {}
    for exp in EXPERIMENTS:
        scorers = {f"pair_{k:02d}": Scorer(generate(exp, k)) for k in range(N_TEST_PAIRS)}
        results, exp_details = {}, {}
        for script in matchers:
            name = script.stem
            per_pair, failed = {}, []
            for pid, s in scorers.items():
                vm = parse_map(work / "outputs" / name / exp / f"{pid}.json", s.n_source, s.n_target)
                if vm is None:
                    failed.append(pid)
                    per_pair[pid] = s.worst()
                else:
                    per_pair[pid] = s.score(vm)
            results[name] = {m: float(np.mean([per_pair[p][m] for p in per_pair])) for m in METRICS}
            exp_details[name] = {"returncode": rcs.get((name, exp)), "failed_pairs": failed, "per_pair": per_pair}
            print(f"[test] {exp} {name}: failed={len(failed)} {results[name]}", flush=True)
        experiments[exp] = {"results": results}
        details[exp] = exp_details
    return experiments, details


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--matchers-dir", default=str(WORKSPACE / "matchers"))
    ap.add_argument("--scores", default=str(WORKSPACE / "scoring" / "scores_test.json"))
    ap.add_argument("--details", default=None, help="optional per-pair JSON")
    ap.add_argument("--log-dir", default=str(WORKSPACE / "tmp" / "eval_logs" / "test"))
    args, _ignored = ap.parse_known_args()  # stray positional args are ignored

    score_path = Path(args.scores)
    if score_path.exists():
        score_path.unlink()
    matchers = find_matchers(Path(args.matchers_dir))
    work = Path(tempfile.mkdtemp(prefix="geco_eval_test_"))
    try:
        rcs = run_all(matchers, work, Path(args.log_dir))
        experiments, details = score_all(matchers, work, rcs)
    finally:
        shutil.rmtree(work, ignore_errors=True)

    diagnostics = {
        exp: {m: {"returncode": d["returncode"], "failed_pairs": len(d["failed_pairs"])} for m, d in ed.items()}
        for exp, ed in details.items()
    }
    out = {"_slice": "test", "experiments": experiments, "_diagnostics": diagnostics}
    score_path.parent.mkdir(parents=True, exist_ok=True)
    score_path.write_text(json.dumps(out, indent=2) + "\n")
    if args.details:
        Path(args.details).parent.mkdir(parents=True, exist_ok=True)
        Path(args.details).write_text(json.dumps(details, indent=1) + "\n")


if __name__ == "__main__":
    main()
