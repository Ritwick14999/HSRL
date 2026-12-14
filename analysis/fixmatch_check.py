"""Pre-registered readings of D53 (Batch 20: FixMatch with our backbone on MHIST).

From saved final test predictions (official test set) and the released labels and vote counts (evaluation only).
Paired by draw (10 draws, one shared test set). BA = balanced accuracy (points, primary), acc and macro F1 as in the
paper's Table 2, SB = soft Brier against the SSA vote share. Rule as D46-D51: mean >= +1.0 and higher in >= 8/10.
Usage: python -I analysis/fixmatch_check.py [--out results/mhist_fixmatch_summary]
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from analysis.aggregate_runs import md_table  # noqa: E402

ROOTS = ["mhist", "mhist_d10", "mhist_votes", "mhist_fixmatch"]
NAMES = {"supervised": "supervised, hard labels", "supervised_soft": "supervised, soft labels", "hsrl": "HSRL (paper settings)",
         "hsrl_soft": "HSRL, soft Stage II", "pv_all": "HSRL + pseudo-votes Stage III (D51)",
         "supsoft_pv_all": "supervised soft + pseudo-votes (D51)", "fixmatch": "FixMatch, our backbone (D53)"}
DRAWS = range(10)
PAPER = {"FixMatch (paper Table 2, from Path-CLIP, ResNet-50)": (70.5, 69.1), "HSRL (paper Table 2)": (86.18, 83.98)}


def run_dir(cfg, k):
    hits = [d for d in (ROOT / "results" / r / f"f{k}s{k}_{cfg}" for r in ROOTS) if (d / "metrics.json").exists()]
    assert len(hits) <= 1, hits
    return hits[0] if hits else None


def score(d, lab):
    f = [d / f"preds_{t}_test.csv" for t in ("stage3", "fixmatch", "supervised")]
    p = pd.read_csv(next(x for x in f if x.exists()))
    L = lab.loc[p.patch_id]
    y, q, p1 = L.majority_label.to_numpy(), (L.votes_g4 / 7).to_numpy(), p.prob_1.to_numpy()
    pred = (p1 > 0.5).astype(int)
    f1 = np.mean([2 * ((pred == c) & (y == c)).sum() / max(1, (pred == c).sum() + (y == c).sum()) for c in (0, 1)])
    return {"bal": 100 * np.mean([(pred[y == c] == c).mean() for c in (0, 1)]), "acc": 100 * (pred == y).mean(),
            "macro_f1": 100 * f1, "soft_brier": np.mean((p1 - q) ** 2), "ssa_rate": 100 * pred.mean()}


def judge(t, a, b):
    d = (t["bal"][a] - t["bal"][b]).dropna()
    if len(d) < len(DRAWS):
        return {"comparison": f"{a} − {b}", "BA mean": None, "draws": f"{len(d)}/{len(DRAWS)} runs", "verdict": "incomplete"}
    n, up = len(d), int((d > 0).sum())
    h = stats.t.ppf(0.975, n - 1) * d.std(ddof=1) / np.sqrt(n)
    da = (t["acc"][a] - t["acc"][b]).dropna()
    return {"comparison": f"{a} − {b}", "BA mean": round(d.mean(), 2), "draws": f"{up}/{n} higher",
            "ci95": f"[{d.mean() - h:+.2f}, {d.mean() + h:+.2f}]", "acc mean": round(da.mean(), 2),
            "verdict": "PASS" if d.mean() >= 1.0 and up >= 8 else "no"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/mhist_fixmatch_summary")
    out = ROOT / ap.parse_args().out
    out.mkdir(parents=True, exist_ok=True)
    lab = pd.read_csv(ROOT / "data/processed/mhist/labels_p10/patches.csv").set_index("patch_id")   # evaluation only
    rows, traj = [], []
    for c in NAMES:
        for k in DRAWS:
            d = run_dir(c, k)
            if d is None:
                continue
            rows.append({"cfg": c, "draw": k, **score(d, lab)})
            if c == "fixmatch":
                traj += [{"draw": k, **h} for h in json.load(open(d / "metrics.json")).get("fixmatch", [])]
    R = pd.DataFrame(rows)
    R.round(4).to_csv(out / "fixmatch_per_draw.csv", index=False)
    t = {m: R.pivot(index="draw", columns="cfg", values=m).reindex(index=list(DRAWS), columns=list(NAMES))
         for m in ("bal", "acc", "macro_f1", "soft_brier", "ssa_rate")}
    md = ["# D53: FixMatch with our backbone on MHIST (pre-registered readings)\n",
          "Official test set (977 images), final model, paired by draw (10 draws). BA = balanced accuracy (points). Rule: "
          "mean ≥ +1.0 and higher in ≥ 8/10 draws. Recorded before running in ASSUMPTIONS.md (D53).\n", "## Means over draws\n",
          md_table(pd.DataFrame([{"config": c, "what": w, "n": int(t["bal"][c].notna().sum()), "bal acc": t["bal"][c].mean(),
                                  "acc": t["acc"][c].mean(), "macro F1": t["macro_f1"][c].mean(),
                                  "soft Brier": t["soft_brier"][c].mean(), "predicted SSA %": t["ssa_rate"][c].mean()}
                                 for c, w in NAMES.items()]).round(3), floatfmt=3), "",
          "Paper rows for reference (accuracy, macro F1; different backbone and, for HSRL, probably a different test set, "
          "see the 2026-11-10 review): " + "; ".join(f"{k}: {a} / {f}" for k, (a, f) in PAPER.items()) + ".\n"]
    res = [judge(t, a, b) for a, b in (("fixmatch", "supervised"), ("fixmatch", "supervised_soft"), ("hsrl", "fixmatch"),
                                       ("hsrl_soft", "fixmatch"), ("pv_all", "fixmatch"), ("supsoft_pv_all", "fixmatch"))]
    md += ["## Paired comparisons\n", md_table(pd.DataFrame(res)), "",
           "**Reading:** " + "; ".join(f"{r['comparison']}: {r['verdict']}" for r in res) +
           ". R1 (does FixMatch with our backbone beat supervised training?) is the first two rows; R2 (does HSRL beat "
           "FixMatch, as the paper's Table 2 claims?) the next two; R3 (pseudo-votes vs FixMatch) the last two.\n"]
    if traj:
        T = pd.DataFrame(traj).groupby("step")[["loss_l", "loss_u", "mask", "pseudo1"]].mean().reset_index()
        md += ["## FixMatch training (mean over draws)\n", "mask = share of pool images above τ = 0.95; pseudo1 = share of "
               "those pseudo-labelled SSA.\n", md_table(T.round(4), floatfmt=4), ""]
    (out / "verdict.md").write_text("\n".join(md), encoding="utf-8")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print("\n".join(md))


if __name__ == "__main__":
    main()
