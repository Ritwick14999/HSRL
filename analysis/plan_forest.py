"""Post-hoc views of the professor's plan for the final presentation (D60 part A; no training, plan runs only).

Reads only summary tables of the plan's runs and the saved test predictions of the plan's MHIST runs. It never reads
FixMatch / FixMatch+ / VoteMatch results (separation rule). Chosen after the results were known, so every
number here is descriptive; the pre-registered verdicts stay those of D45-D56.

Writes results/plan_forest_summary/:
  forest.csv            the plan's two losses vs HSRL, per setting: mean, 95% t-interval, draws higher, sign-test p
  claims.csv            sign-test p-values for the plan comparisons quoted in the final deck
  panel.csv             MHIST official split: agreement with the majority of the other six pathologists (plan rows)
  collapse_f0s0.csv     Gleason fold 0 seed 0: Stage I feature spread / spread before training, per epoch
  summary.json          panel means and the single-pathologist reference (read by the deck build script)
  report.md

Usage: python -I analysis/plan_forest.py
"""
import io
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from analysis.posthoc_stats import (fmt_p, mhist_test_votes, paired, panel_agreement,  # noqa: E402
                                   pathologist_agreement)
OUT = ROOT / "results" / "plan_forest_summary"
R = ROOT / "results"


# ---------------------------------------------------------------- inputs
def mhist_official():
    return pd.read_csv(R / "followup_check" / "mhist_per_draw.csv")          # draws 0-9, balanced accuracy (%)


def paperlike():
    d = pd.read_csv(R / "plan_paperlike_gleason_summary" / "paperlike_per_draw.csv")
    return d.pivot(index="draw", columns="cfg", values="bal")


def gleason(metric="bal"):
    a = pd.read_csv(R / "plan_gleason_baselines_summary" / "gleason_plan_per_run.csv")
    b = pd.read_csv(R / "plan_paperlike_gleason_summary" / "gleason_per_run.csv")
    d = pd.concat([a, b]).drop_duplicates(["cfg", "fold", "seed"])
    return d.pivot_table(index=["fold", "seed"], columns="cfg", values=metric)


def gleason_hsrl_paper():
    """HSRL with the paper's settings (hard Stage II targets), Batch 1, balanced accuracy in %."""
    d = pd.read_csv(R / "main_summary" / "all_test_metrics.csv")
    d = d[(d.cfg == "hsrl") & (d.stage == "final") & (d.subset == "overall")]
    return d.set_index(["fold", "seed"])["bal_acc"] * 100


def mhist_coverage90():
    a = pd.read_csv(R / "mhist_ext_pseudo_coverage" / "per_run.csv")
    b = pd.read_csv(R / "mhist_d10_pseudo_coverage" / "per_run.csv")
    d = pd.concat([a, b])
    d = d[d.root.isin(["results/mhist", "results/mhist_ext", "results/mhist_d10"])]
    d = d.drop_duplicates(["cfg", "fold"])
    return d.pivot(index="fold", columns="cfg", values="cov@prec0.90") * 100


def main():
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------ A1 forest: the plan's two losses vs HSRL, three settings
    mo, pl, gl = mhist_official(), paperlike(), gleason()
    rows = []
    settings = [
        ("MHIST, official split", "10 draws", mo, "hsrl_soft", "hsrl", {"supported": "supported", "interval": "interval"}),
        ("MHIST, paper-like protocol", "5 draws", pl, "hsrl_soft_rs", "hsrl_rs",
         {"supported": "supported_rs", "interval": "interval_rs"}),
        ("Gleason2019", "15 runs", gl, "hsrl_soft", None, {"supported": "supported_linked", "interval": "interval_linked"}),
    ]
    g_paper = gleason_hsrl_paper()
    for name, unit, tab, base_soft, base_paper, meth in settings:
        for label, col in meth.items():
            for base_name, base in (("HSRL, soft Stage II (plan's matched baseline)", base_soft),
                                    ("HSRL, paper settings", base_paper)):
                if base is None:                                   # Gleason paper-settings HSRL lives in Batch 1
                    b = g_paper.reindex(tab.index).values
                else:
                    b = tab[base].values
                s = paired(tab[col].values, b)
                rows.append(dict(setting=name, unit=unit, method=label, baseline=base_name,
                                 method_mean=float(np.mean(tab[col].values)), baseline_mean=float(np.mean(b)), **s))
    forest = pd.DataFrame(rows)
    forest.to_csv(OUT / "forest.csv", index=False, float_format="%.6f")

    # ------------------------------------------------ A2 sign tests for the plan claims quoted in the deck
    claims = []
    def add(claim, metric, a, b, where):
        s = paired(a, b)
        claims.append(dict(claim=claim, metric=metric, where=where, **s))
    add("supported - supervised_soft", "balanced accuracy", mo.supported, mo.supervised_soft, "MHIST official, 10 draws")
    add("interval - supervised_soft", "balanced accuracy", mo.interval, mo.supervised_soft, "MHIST official, 10 draws")
    add("supported_counts - hsrl_soft", "balanced accuracy", gl.supported_counts, gl.hsrl_soft, "Gleason, 15 runs")
    add("supported_rs - hsrl_rs", "balanced accuracy", pl.supported_rs, pl.hsrl_rs, "MHIST paper-like, 5 draws")
    add("interval_rs - hsrl_rs", "balanced accuracy", pl.interval_rs, pl.hsrl_rs, "MHIST paper-like, 5 draws")
    add("supported_rs - hsrl_rs", "accuracy", paperlike_acc().supported_rs, paperlike_acc().hsrl_rs,
        "MHIST paper-like, 5 draws")
    gp = gleason("prec70")
    add("supported_linked - hsrl_soft", "pseudo-label precision at 70% coverage", gp.supported_linked, gp.hsrl_soft,
        "Gleason, 15 runs")
    add("interval_linked - hsrl_soft", "pseudo-label precision at 70% coverage", gp.interval_linked, gp.hsrl_soft,
        "Gleason, 15 runs")
    cv = mhist_coverage90()
    add("supported - hsrl_soft", "coverage at 90% pseudo-label precision", cv.supported, cv.hsrl_soft,
        "MHIST official, 10 draws")
    add("interval - hsrl_soft", "coverage at 90% pseudo-label precision", cv.interval, cv.hsrl_soft,
        "MHIST official, 10 draws")
    claims = pd.DataFrame(claims)
    claims.to_csv(OUT / "claims.csv", index=False, float_format="%.6f")
    cov_means = cv[["hsrl_soft", "supported", "interval"]].mean()

    # ------------------------------------------------ A3 agreement with a pathologist panel (plan rows, MHIST official)
    votes = mhist_test_votes()
    runs = {"hsrl": "f{d}s{d}_hsrl", "hsrl_soft": "f{d}s{d}_hsrl_soft", "supported": "f{d}s{d}_supported",
            "interval": "f{d}s{d}_interval", "supervised_soft": "f{d}s{d}_supervised_soft"}
    roots = {"hsrl": ("mhist", "mhist_d10"), "hsrl_soft": ("mhist", "mhist_d10"), "supported": ("mhist_ext", "mhist_d10"),
             "interval": ("mhist_ext", "mhist_d10"), "supervised_soft": ("mhist", "mhist_d10")}
    prow = []
    for m, pat in runs.items():
        for d in range(10):
            root = roots[m][0] if d < 5 else roots[m][1]
            run = R / root / pat.format(d=d)
            f = run / ("preds_supervised_test.csv" if m.startswith("supervised") else "preds_stage3_test.csv")
            p = pd.read_csv(f).set_index("patch_id").join(votes, how="inner")
            pred = (p.prob_1.values >= 0.5).astype(int)
            prow.append(dict(method=m, draw=d, n=len(p), acc=100 * float((pred == (p.k.values >= 4)).mean()),
                             panel=100 * panel_agreement(p.k.values, pred)))
    panel = pd.DataFrame(prow)
    ref = 100 * pathologist_agreement(votes.k.values)
    panel.to_csv(OUT / "panel.csv", index=False, float_format="%.6f")
    pw = panel.pivot(index="draw", columns="method", values="panel")
    # consistency check against the recorded accuracy of the same runs (followup_check: balanced acc, so use acc only
    # as a sanity bound): every run must score all 977 test images
    assert (panel.n == len(votes)).all(), "a run does not cover the full test set"

    # ------------------------------------------------ A4 collapse curve, Gleason fold 0 seed 0
    cur = {}
    for label, run in (("HSRL", R / "soft" / "f0s0_hsrl_soft"),
                       ("Supported ordering", R / "gleason_ext" / "f0s0_supported_linked"),
                       ("Interval loss", R / "gleason_plan" / "f0s0_interval_linked")):
        mon = pd.read_csv(run / "stage1_monitor.csv")
        s0 = float(mon.loc[mon.epoch == -1, "val_spread_sq"].iloc[0])
        cur[label] = mon.set_index("epoch")["val_spread_sq"] / s0
    collapse = pd.DataFrame(cur)
    collapse.to_csv(OUT / "collapse_f0s0.csv", float_format="%.6f")

    # ------------------------------------------------ report
    L = ["# Post-hoc views of the professor's plan (D60 part A; no training, plan runs only)", "",
         "Chosen after the results were known, for the final presentation. Descriptive: the pre-registered verdicts are "
         "those of D45–D56. Balanced accuracy in points. CI = 95% t-interval over draws or runs (optimistic: MHIST draws "
         "share one test set; Gleason runs share 3 test-slide sets). p = two-sided exact sign test on the paired "
         "differences (ties dropped). No FixMatch, FixMatch+ or VoteMatch number is read here.", "",
         "## A1. The plan's losses vs HSRL in every setting", "",
         "| setting | method | baseline | method | baseline | Δ | 95% CI | higher | p |", "|---|---|---|---|---|---|---|---|---|"]
    for r in forest.itertuples():
        L.append(f"| {r.setting} ({r.unit}) | {r.method} | {r.baseline} | {r.method_mean:.2f} | {r.baseline_mean:.2f} | "
                 f"{r.mean:+.2f} | [{r.ci_lo:+.2f}, {r.ci_hi:+.2f}] | {r.higher}/{r.n} | {fmt_p(r.sign_p)} |")
    m = forest[forest.baseline.str.startswith("HSRL, soft")]
    L += ["", f"Against the plan's matched baseline, {int((m['mean'] > 0).sum())} of {len(m)} estimates are positive "
          f"(range {m['mean'].min():+.2f} to {m['mean'].max():+.2f}).", "",
          "## A2. Sign tests for the plan comparisons quoted in the deck", "",
          "| comparison | metric | where | Δ | higher | p |", "|---|---|---|---|---|---|"]
    for r in claims.itertuples():
        L.append(f"| {r.claim} | {r.metric} | {r.where} | {r.mean:+.2f} | {r.higher}/{r.n} | {fmt_p(r.sign_p)} |")
    L += ["", f"MHIST coverage at 90% pseudo-label precision (means, %): HSRL soft {cov_means.hsrl_soft:.1f}, "
          f"supported {cov_means.supported:.1f}, interval {cov_means.interval:.1f}.", "",
          "## A3. Agreement with a pathologist panel (MHIST official split, 10 draws)", "",
          "Each model's prediction against the majority of six of the seven pathologists, averaged over which one is left "
          "out; a 3–3 tie counts as half. The same rule applied to the left-out pathologist's own vote gives the "
          f"single-pathologist reference: **{ref:.1f}%** (REPORT §12.17: 78.1%).", "",
          "| method | agreement with the other six (%) | accuracy vs the 7-reader majority (%) |", "|---|---|---|"]
    for mth, g in panel.groupby("method", sort=False):
        L.append(f"| {mth} | {g.panel.mean():.1f} | {g.acc.mean():.1f} |")
    for a, b in (("interval", "hsrl"), ("supported", "hsrl"), ("interval", "hsrl_soft"), ("supported", "hsrl_soft")):
        s = paired(pw[a], pw[b])
        L.append(f"\n{a} − {b}: {s['mean']:+.2f} points, higher in {s['higher']}/10, p = {fmt_p(s['sign_p'])}")
    L += ["", "## A4. Stage I collapse, Gleason fold 0 seed 0", "",
          "Feature spread on the validation images divided by the spread before training (A3.3: collapse < 0.1, escape "
          "> 0.5). Values in collapse_f0s0.csv.", "",
          "| epoch | " + " | ".join(collapse.columns) + " |", "|---|" + "---|" * len(collapse.columns)]
    for ep in (-1, 0, 5, 10, 15, 20, 25, 29):
        if ep in collapse.index:
            L.append(f"| {ep} | " + " | ".join(f"{v:.3f}" for v in collapse.loc[ep]) + " |")
    summary = dict(pathologist_reference=round(ref, 3),
                   panel_means={m: round(float(g.panel.mean()), 4) for m, g in panel.groupby("method", sort=False)},
                   coverage90_means={k: round(float(v), 4) for k, v in cov_means.items()})
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")
    (OUT / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


def paperlike_acc():
    d = pd.read_csv(R / "plan_paperlike_gleason_summary" / "paperlike_per_draw.csv")
    return d.pivot(index="draw", columns="cfg", values="acc")


if __name__ == "__main__":
    main()
