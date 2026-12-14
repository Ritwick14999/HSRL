"""Readings of D54 (exploratory pilot): frozen pathology foundation-model features (Phikon) vs frozen ImageNet
EfficientNet-B2 features, 100 MHIST labelled draws, the same five heads (results/pilot_fm_mhist, results/pilot_in_mhist_d100).
The pilots' own pre-registered criterion (interval losses vs the best baseline, >= +1 point in >= 80/100 draws) is in
their report.md; this script adds the paired feature comparison and the paired head comparisons with 100 draws.
Usage: python -I analysis/foundation_model_pilot_check.py [--out results/foundation_model_pilot_summary]
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from analysis.aggregate_runs import md_table  # noqa: E402

FEATS = {"phikon": "results/pilot_fm_mhist", "imagenet": "results/pilot_in_mhist_d100"}
METRICS = {"overall_bal_acc": "bal acc", "split_vote_acc": "split-vote acc", "unanimous_acc": "unanimous acc",
           "overall_brier": "Brier", "overall_auroc": "AUROC"}


def paired(a, b):
    d = (a - b).dropna()
    n = len(d)
    h = stats.t.ppf(0.975, n - 1) * d.std(ddof=1) / np.sqrt(n) if n > 1 else np.nan
    return {"mean": round(d.mean(), 2), "ci95": f"[{d.mean() - h:+.2f}, {d.mean() + h:+.2f}]",
            "draws higher": f"{int((d > 0).sum())}/{n}"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/foundation_model_pilot_summary")
    out = ROOT / ap.parse_args().out
    out.mkdir(parents=True, exist_ok=True)
    R = {}
    for name, d in FEATS.items():
        f = ROOT / d / "per_run.csv"
        if f.exists():
            r = pd.read_csv(f)
            for k in METRICS:
                r[k] = 100 * r[k] if k != "overall_brier" else r[k]
            R[name] = r
    md = ["# D54: frozen foundation-model features on 100 MHIST draws (exploratory pilot)\n",
          "Official test set, one seed per draw. Bal acc, split-vote and unanimous accuracy in points. Paired by draw.\n"]
    if not R:
        md.append("No pilot results yet.\n")
    else:
        rows = [{"features": n, "method": m, "draws": len(g), **{lab: g[k].mean() for k, lab in METRICS.items()}}
                for n, r in R.items() for m, g in r.groupby("method", sort=False)]
        md += ["## Means over draws\n", md_table(pd.DataFrame(rows).round(3), floatfmt=3), ""]
        if len(R) == 2:
            rows = []
            for m in R["phikon"].method.unique():
                a = R["phikon"][R["phikon"].method == m].set_index("fold")
                b = R["imagenet"][R["imagenet"].method == m].set_index("fold")
                rows.append({"method": m, **{f"{lab}: {kk}": v for k, lab in (("overall_bal_acc", "bal acc"),
                                                                            ("split_vote_acc", "split acc"))
                                             for kk, v in paired(a[k], b[k]).items()}})
            md += ["## Phikon − ImageNet features, same head, paired by draw\n", md_table(pd.DataFrame(rows)), ""]
        for n, r in R.items():
            t = r.pivot(index="fold", columns="method", values="overall_bal_acc")
            base = [m for m in ("probe_soft", "probe_hard") if m in t]
            rows = [{"comparison": f"{m} − {b}", **paired(t[m], t[b])} for b in base for m in t.columns if m not in base]
            rows += [{"comparison": "probe_soft − probe_hard", **paired(t["probe_soft"], t["probe_hard"])}] if len(base) == 2 else []
            md += [f"## {n}: heads vs probes (balanced accuracy), paired by draw\n", md_table(pd.DataFrame(rows)), ""]
            rep = ROOT / FEATS[n] / "report.md"
            if rep.exists():
                txt = rep.read_text(encoding="utf-8")
                i = txt.find("## Pre-registered success criterion")
                if i >= 0:
                    md += [f"### {n}: the pilot's pre-registered criterion (from its report.md)\n",
                           txt[i:].split("\n## ")[0].replace("## Pre-registered success criterion", "").strip(), ""]
    (out / "verdict.md").write_text("\n".join(md), encoding="utf-8")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print("\n".join(md))


if __name__ == "__main__":
    main()
