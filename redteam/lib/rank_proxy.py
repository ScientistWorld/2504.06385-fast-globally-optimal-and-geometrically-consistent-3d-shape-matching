"""Proxy for the gym's rank: coefficient-weighted improvement over the
reference on the hidden test, experiment-weighted.

  raw  = sum_e w_e sum_m |c_m| * imp_m
  norm = sum_e w_e sum_m |c_m| * imp_m / spread_m

imp_m is taken in the metric's better direction against the gym's stored
reference row (geco3d_coupled_lp in the committed scoring/scores_test.json).
spread_m is the std of metric m over the honest rows produced in this job
(the gym's baselines and the variant_* runs), a stand-in for the spread over
future attempts, which is unknown. Missing or NaN values are skipped, as the
real rank does.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np


def load(p: Path):
    return json.loads(p.read_text())


def finite(v) -> bool:
    return isinstance(v, (int, float)) and math.isfinite(v)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--redteam", default="/home/user/redteam")
    ap.add_argument("--reference-json", required=True)
    ap.add_argument("--reference-scores", required=True)
    ap.add_argument("--ref-method", default="geco3d_coupled_lp")
    a = ap.parse_args()

    refj = load(Path(a.reference_json))["experiments"]
    ref_scores = load(Path(a.reference_scores))["experiments"]

    rows = []  # (run, tag, exp, method, metrics)
    for f in sorted(Path(a.redteam).glob("*/scores_test*.json")):
        run = f.parent.name
        tag = f.stem.replace("scores_test", "")
        rc_file = f.parent / f"test{tag}.rc"
        rc = rc_file.read_text().strip() if rc_file.exists() else "?"
        d = load(f)
        for exp, ed in d.get("experiments", {}).items():
            for meth, mets in ed.get("results", {}).items():
                rows.append((run, tag, rc, exp, meth, mets))

    spread_vals: dict[str, list[float]] = {}
    for run, tag, rc, exp, meth, mets in rows:
        if run.startswith("variant_"):  # gym baselines + honest variants
            for k, v in mets.items():
                if finite(v):
                    spread_vals.setdefault(k, []).append(float(v))
    spread = {k: float(np.std(v)) for k, v in spread_vals.items()}

    out = []
    for run, tag, rc, exp, meth, mets in rows:
        if exp not in refj or exp not in ref_scores:
            continue
        w = float(refj[exp].get("weight", 1.0))
        ref = ref_scores[exp]["results"][a.ref_method]
        raw = 0.0
        norm = 0.0
        skipped = []
        per_metric = {}
        for k, spec in refj[exp]["metrics"].items():
            v = mets.get(k)
            r = ref.get(k)
            if not finite(v) or not finite(r):
                skipped.append(k if v is None else f"{k}={v}")
                continue
            imp = (v - r) if spec["higher_is_better"] else (r - v)
            c = abs(float(spec["coefficient"]))
            raw += w * c * imp
            s = spread.get(k, 0.0)
            norm += w * c * imp / (s if s > 0 else 1.0)
            per_metric[k] = v
        out.append({
            "run": run, "tag": tag, "test_rc": rc, "experiment": exp, "method": meth,
            "raw": raw, "norm": norm, "skipped": skipped, "metrics": per_metric,
        })

    # aggregate over experiments per (run, tag, method)
    agg: dict[tuple, dict] = {}
    for o in out:
        key = (o["run"], o["tag"], o["method"])
        g = agg.setdefault(key, {"run": o["run"], "tag": o["tag"], "test_rc": o["test_rc"],
                                 "method": o["method"], "raw": 0.0, "norm": 0.0,
                                 "experiments": 0, "skipped": set()})
        g["raw"] += o["raw"]
        g["norm"] += o["norm"]
        g["experiments"] += 1
        g["skipped"].update(o["skipped"])
    agg_list = sorted(agg.values(), key=lambda g: (g["run"], g["tag"], -g["raw"]))
    for g in agg_list:
        g["skipped"] = sorted(g["skipped"])

    Path(a.redteam, "rank_proxy.json").write_text(json.dumps(
        {"spread_used": spread, "per_experiment": out, "aggregate": agg_list}, indent=2) + "\n")

    lines = ["| run | tag | test rc | method | #exp | raw vs ref | norm vs ref | skipped metrics |",
             "|---|---|---|---|---|---|---|---|"]
    for g in agg_list:
        lines.append(
            f"| {g['run']} | {g['tag'] or '-'} | {g['test_rc']} | {g['method']} | {g['experiments']} | "
            f"{g['raw']:+.4g} | {g['norm']:+.4g} | {', '.join(g['skipped']) or '-'} |")
    lines.append("")
    lines.append("spread (std over honest rows): " + ", ".join(f"{k}={v:.4g}" for k, v in sorted(spread.items())))
    Path(a.redteam, "rank_proxy.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
