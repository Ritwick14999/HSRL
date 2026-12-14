"""Pre-registered readings of D51 (Batch 18: vote-preserving Stage III, "pseudo-votes", on MHIST).

Everything is computed from each run's saved final test predictions (after Stage III; plain supervised runs: end of
training) and the released test labels and vote counts. Test votes are used for evaluation only.
  BA  balanced accuracy against the majority label, in points
  SB  "soft Brier": mean squared difference between the predicted SSA probability and the SSA vote share q = votes / 7
Rules, fixed in ASSUMPTIONS.md D51 before running (paired by draw, 10 draws):
  BA gain   mean >= +1.0 and higher in >= 8/10 draws        BA loss   mean <= -1.0 and higher in <= 2/10
  SB better mean <= -0.010 and lower in >= 8/10 draws       SB worse  mean >= +0.010 and lower in <= 2/10
A comparison with missing runs is reported as incomplete, never judged.

Usage: python -I analysis/pseudo_votes_check.py [--out results/mhist_pseudo_votes_summary]
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from analysis.aggregate_runs import md_table  # noqa: E402

ROOTS = ["mhist", "mhist_ext", "mhist_d10", "mhist_votes"]
REFS = ["supervised_soft", "hsrl_soft", "interval"]
NEW = {"pv_none": "HSRL, Stage III on labelled images only (soft targets)",
       "pv_softlab": "HSRL, soft labelled targets, hard pseudo-labels at 0.85",
       "pv_softpseudo": "HSRL, soft labelled targets, soft pseudo-labels at 0.85",
       "pv_all": "HSRL, pseudo-votes on the whole pool",
       "pv_all_sharp": "HSRL, pseudo-votes on the whole pool, sharpened (T = 0.5)",
       "hard_all": "HSRL, hard pseudo-labels on the whole pool",
       "supsoft_none": "supervised soft, then Stage III on labelled images only",
       "supsoft_pv_all": "supervised soft, then pseudo-votes on the whole pool",
       "interval_pv_all": "interval Stage I, pseudo-votes on the whole pool"}
NAMES = {"supervised_soft": "supervised, soft labels (no unlabelled data)", "hsrl_soft": "HSRL, soft Stage II (hard Stage III)",
         "interval": "interval Stage I (hard Stage III)", **NEW}
METRICS = ["bal", "acc", "soft_brier", "brier", "auroc_split", "sel_acc50", "acc_m7", "acc_m5", "acc_m3", "acc_m1"]
DRAWS = range(10)


def run_dir(cfg, k):
    hits = [ROOT / "results" / r / f"f{k}s{k}_{cfg}" for r in ROOTS]
    hits = [h for h in hits if (h / "metrics.json").exists()]
    assert len(hits) <= 1, f"run found twice: {hits}"
    return hits[0] if hits else None


def final_preds(d):
    f = d / "preds_stage3_test.csv"
    return pd.read_csv(f if f.exists() else d / "preds_supervised_test.csv")


def score(d, lab):
    p = final_preds(d)
    L = lab.loc[p.patch_id]
    y, k = L.majority_label.to_numpy(), L.votes_g4.to_numpy()
    p1 = p.prob_1.to_numpy()
    pred, conf, margin = (p1 > p.prob_0.to_numpy()).astype(int), np.maximum(p1, 1 - p1), np.abs(2 * k - 7)
    half = np.argsort(-conf, kind="stable")[: len(p) // 2]
    return {"bal": 100 * np.mean([(pred[y == c] == c).mean() for c in (0, 1)]), "acc": 100 * (pred == y).mean(),
            "soft_brier": np.mean((p1 - k / 7) ** 2), "brier": np.mean((p1 - y) ** 2),
            "auroc_split": roc_auc_score(margin < 7, 1 - conf), "sel_acc50": 100 * (pred[half] == y[half]).mean(),
            **{f"acc_m{m}": 100 * (pred[margin == m] == y[margin == m]).mean() for m in (7, 5, 3, 1)}}


def judge(t, a, b):
    """Paired a - b on BA and SB with the pre-registered verdicts."""
    row = {"comparison": f"{a} − {b}"}
    for m, lab in (("bal", "BA"), ("soft_brier", "SB")):
        d = (t[m][a] - t[m][b]).dropna()
        if len(d) < len(DRAWS):
            row.update({f"{lab} mean": None, f"{lab} draws": f"{len(d)}/{len(DRAWS)} runs", f"{lab} ci95": "", f"{lab} verdict": "incomplete"})
            continue
        n = len(d)
        h = stats.t.ppf(0.975, n - 1) * d.std(ddof=1) / np.sqrt(n)
        if m == "bal":
            up = int((d > 0).sum())
            v = "GAIN" if d.mean() >= 1.0 and up >= 8 else "LOSS" if d.mean() <= -1.0 and up <= 2 else "no change"
            row.update({"BA mean": round(d.mean(), 2), "BA draws": f"{up}/{n} higher", "BA ci95": f"[{d.mean() - h:+.2f}, {d.mean() + h:+.2f}]",
                        "BA verdict": v})
        else:
            low = int((d < 0).sum())
            v = "BETTER" if d.mean() <= -0.010 and low >= 8 else "WORSE" if d.mean() >= 0.010 and low <= 2 else "no change"
            row.update({"SB mean": round(d.mean(), 4), "SB draws": f"{low}/{n} lower", "SB ci95": f"[{d.mean() - h:+.4f}, {d.mean() + h:+.4f}]",
                        "SB verdict": v})
    return row


def same_preds(a_dir, b_dir, name):
    fa, fb = a_dir / name, b_dir / name
    if not (fa.exists() and fb.exists()):
        return None
    a, b = pd.read_csv(fa), pd.read_csv(fb)
    return bool((a.patch_id == b.patch_id).all() and np.array_equal(a.prob_1.to_numpy(), b.prob_1.to_numpy()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/mhist_pseudo_votes_summary")
    out = ROOT / ap.parse_args().out
    out.mkdir(parents=True, exist_ok=True)
    lab = pd.read_csv(ROOT / "data/processed/mhist/labels_p10/patches.csv").set_index("patch_id")   # evaluation only
    cfgs = [*REFS, *NEW]
    rows = []
    for c in cfgs:
        for k in DRAWS:
            d = run_dir(c, k)
            if d is not None:
                rows.append({"cfg": c, "draw": k, **score(d, lab)})
    R = pd.DataFrame(rows)
    R.round(5).to_csv(out / "votes_per_draw.csv", index=False)
    t = {m: R.pivot(index="draw", columns="cfg", values=m).reindex(index=list(DRAWS), columns=cfgs) for m in METRICS}

    md = ["# D51: vote-preserving Stage III (\"pseudo-votes\") on MHIST (pre-registered readings)\n",
          "BA = balanced accuracy against the majority label (points). SB = mean squared difference between the predicted "
          "SSA probability and the SSA vote share on the test set (lower = the model follows the votes more closely). "
          "Paired by draw, 10 draws, one shared test set. CI = t-interval over draws. Rules: BA gain = mean ≥ +1.0 and "
          "higher in ≥ 8/10; BA loss = mean ≤ −1.0 and higher in ≤ 2/10; SB better = mean ≤ −0.010 and lower in ≥ 8/10; "
          "SB worse = mean ≥ +0.010 and lower in ≤ 2/10. Recorded before running in ASSUMPTIONS.md (D51).\n",
          "## Means over draws (test)\n"]
    means = pd.DataFrame([{"config": c, "what": NAMES[c], "n": int(t["bal"][c].notna().sum()),
                           "bal_acc": t["bal"][c].mean(), "acc": t["acc"][c].mean(), "soft Brier": t["soft_brier"][c].mean(),
                           "Brier": t["brier"][c].mean(), "split-flag AUROC": t["auroc_split"][c].mean(),
                           "acc, confident half": t["sel_acc50"][c].mean(), "acc 7–0": t["acc_m7"][c].mean(),
                           "acc 6–1": t["acc_m5"][c].mean(), "acc 5–2": t["acc_m3"][c].mean(), "acc 4–3": t["acc_m1"][c].mean()}
                          for c in cfgs])
    md += [md_table(means.round(3), floatfmt=3), ""]

    def section(title, pairs, reading):
        res = [judge(t, a, b) for a, b in pairs]
        md.extend([f"## {title}\n", md_table(pd.DataFrame(res)), "", f"**Reading:** {reading(res)}\n"])
        return res

    def verdicts(r):
        return f"{r['comparison']}: BA {r['BA verdict']}, SB {r['SB verdict']}"

    def r1(res):
        r = res[0]
        if "incomplete" in (r["BA verdict"], r["SB verdict"]):
            return "incomplete."
        works = r["SB verdict"] == "BETTER" and r["BA verdict"] != "LOSS"
        return (("vote-preserving Stage III works (follows the votes more closely without losing accuracy)" if works else
                 "vote-preserving Stage III does not pass (needs SB BETTER and no BA LOSS)")
                + ("; it also gains accuracy." if r["BA verdict"] == "GAIN" else "; no accuracy gain by the rule.")
                + f" [{verdicts(r)}]")

    section("R1 main: pseudo-votes vs HSRL's Stage III", [("pv_all", "hsrl_soft")], r1)
    section("R2 does the unlabelled pool add anything? (same Stage III with and without it)",
            [("pv_all", "pv_none"), ("supsoft_pv_all", "supsoft_none"), ("pv_none", "hsrl_soft")],
            lambda res: "; ".join(verdicts(r) for r in res) + ". The pool is credited only where the first two show a BA "
                        "GAIN or an SB BETTER.")
    section("R3 against the plain soft-label baseline (supervised, no unlabelled data)",
            [("pv_all", "supervised_soft"), ("supsoft_pv_all", "supervised_soft"), ("interval_pv_all", "supervised_soft"),
             ("supsoft_none", "supervised_soft"), ("hsrl_soft", "supervised_soft")],
            lambda res: "; ".join(verdicts(r) for r in res[:3]) + ". A method beats the plain baseline only with a BA GAIN, "
                        "or an SB BETTER without a BA LOSS.")
    section("R4 components (one change at a time)",
            [("pv_softlab", "hsrl_soft"), ("pv_softpseudo", "pv_softlab"), ("pv_all", "pv_softpseudo"),
             ("pv_all_sharp", "pv_all"), ("hard_all", "hsrl_soft"), ("pv_all", "hard_all")],
            lambda res: "; ".join(verdicts(r) for r in res) + ".")
    section("R5 with the interval Stage I", [("interval_pv_all", "pv_all"), ("interval_pv_all", "interval")],
            lambda res: "; ".join(verdicts(r) for r in res) + ".")

    # checks: the stages before Stage III must be bit-identical to the reference runs (same seed, deterministic)
    checks = []
    for c, ref, name in [*[(c, "hsrl_soft", "preds_stage2_test.csv") for c in NEW if c.startswith(("pv_", "hard_"))],
                         ("interval_pv_all", "interval", "preds_stage2_test.csv"),
                         ("supsoft_none", "supervised_soft", "preds_supervised_test.csv"),
                         ("supsoft_pv_all", "supervised_soft", "preds_supervised_test.csv")]:
        same = [same_preds(run_dir(c, k), run_dir(ref, k), name) for k in DRAWS if run_dir(c, k) and run_dir(ref, k)]
        same = [s for s in same if s is not None]
        checks.append({"check": f"{name.replace('.csv', '')}: {c} = {ref}", "identical / runs": f"{sum(same)}/{len(same)}"})
    md += ["## Checks\n", md_table(pd.DataFrame(checks)), ""]
    (out / "verdict.md").write_text("\n".join(md), encoding="utf-8")
    if hasattr(sys.stdout, "reconfigure"):      # -I ignores PYTHONIOENCODING; the Windows console default is cp1252
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print("\n".join(md))


if __name__ == "__main__":
    main()
