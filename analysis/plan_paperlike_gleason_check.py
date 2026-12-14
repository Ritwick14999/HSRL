"""Pre-registered readings of D55 (paper-like MHIST protocol, Gleason linkage to 5 seeds, Gleason contradicted
constraints with real reader links).

From saved final test predictions and the released labels / votes (evaluation only). Missing runs are reported as
"incomplete"; the script can be run at any time.
Part A, MHIST paper-like protocol (labels_p10allrs: random split, 10% of all images labelled; each draw has its own
  test set, so draws are paired by draw). Draws 0-4. BA = balanced accuracy, acc = accuracy (the paper's metric).
  Rule (as D45 for 5 draws): mean >= +1.0 and higher in >= 4/5 draws; judged on BA and on accuracy separately.
Part B, Gleason linkage (supported ordering with linked / permuted / counts-only votes), 15 pairs (folds 0-2 x seeds
  0-4), non-tie test patches. Linkage rule (D45 scaled to 15 runs): mean >= +1.0, higher in >= 12/15 pairs and in all
  3 fold means. "No linkage effect of 1 point or more" if the 95% CI of the paired mean lies inside (-1.0, +1.0).
  Against hsrl_soft: the Gleason rule of D52 (mean >= +1.0, >= 12/15 pairs, >= 2/3 fold means).
Part C, Gleason contradicted constraints (plan §6). Primary: pseudo-label precision at 70% coverage of the unlabelled
  pool (hidden labels, diagnostics only), drop_contradicted_linked vs hsrl_soft AND vs drop_random_linked, Gleason rule.
  BA by the same rule alongside; drop_contradicted_linked - supported_linked reported.
Usage: python -I analysis/plan_paperlike_gleason_check.py [--out results/plan_paperlike_gleason_summary]
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from analysis.aggregate_runs import md_table  # noqa: E402
from pseudo_coverage import curve  # noqa: E402

PAPER_ACC = 86.18      # HSRL, paper Table 2 (MHIST, 10% labelled)

# ---- Part A: MHIST paper-like protocol ----
A_NAMES = {"supervised_rs": "supervised, hard labels", "supervised_soft_rs": "supervised, soft labels",
           "hsrl_rs": "HSRL, paper settings (D48)", "hsrl_soft_rs": "HSRL, soft Stage II",
           "supported_rs": "supported ordering (plan §3)", "interval_rs": "interval loss (plan §3)",
           "fixmatch_rs": "FixMatch, our backbone"}
A_SRC = {"supervised_rs": "mhist_paperproto", "hsrl_rs": "mhist_paperproto"}
A_PAIRS = [("supported_rs", "hsrl_soft_rs"), ("interval_rs", "hsrl_soft_rs"),
           ("supported_rs", "hsrl_rs"), ("interval_rs", "hsrl_rs"),
           ("supported_rs", "supervised_soft_rs"), ("interval_rs", "supervised_soft_rs"),
           ("fixmatch_rs", "hsrl_rs"), ("fixmatch_rs", "supervised_rs")]
DRAWS = range(5)

# ---- Parts B and C: Gleason ----
READERS = [f"r{k}" for k in range(1, 7)]
G_NAMES = {"hsrl_soft": "HSRL, soft Stage II (Batch 3)", "supported_linked": "supported ordering, real reader links",
           "supported_permuted": "supported ordering, shuffled reader links", "supported_counts": "supported ordering, counts only",
           "drop_contradicted_linked": "HSRL hinges minus those the linked votes prove false",
           "drop_random_linked": "control: the same number of hinges dropped at random"}
G_SRC = {"hsrl_soft": "soft", "drop_contradicted_linked": "gleason_drop", "drop_random_linked": "gleason_drop"}
G_PAIRS = [(f, s) for f in range(3) for s in range(5)]


def first(d, tags):
    return next((d / f"preds_{t}_test.csv" for t in tags if (d / f"preds_{t}_test.csv").exists()), None)


def score_mhist(d, lab):
    p = pd.read_csv(first(d, ("stage3", "fixmatch", "supervised")))
    L = lab.loc[p.patch_id]
    y, q, p1 = L.majority_label.to_numpy().astype(int), (L.votes_g4 / L.n_readers).to_numpy(), p.prob_1.to_numpy()
    pred = (p1 > 0.5).astype(int)
    f1 = np.mean([2 * ((pred == c) & (y == c)).sum() / max(1, (pred == c).sum() + (y == c).sum()) for c in (0, 1)])
    return {"bal": 100 * np.mean([(pred[y == c] == c).mean() for c in (0, 1)]), "acc": 100 * (pred == y).mean(),
            "macro_f1": 100 * f1, "soft_brier": np.mean((p1 - q) ** 2), "n_test": len(y)}


def score_gleason(d, lab):
    p = pd.read_csv(first(d, ("stage3",)))
    L = lab.loc[p.patch_id]
    ok = ~L.tie.astype(bool).to_numpy()
    y, q, p1 = L.majority_label.to_numpy()[ok].astype(int), L.q.to_numpy()[ok], p.prob_1.to_numpy()[ok]
    pred = (p1 > 0.5).astype(int)
    out = {"bal": 100 * np.mean([(pred[y == c] == c).mean() for c in (0, 1)]), "acc": 100 * (pred == y).mean(),
           "soft_brier": np.mean((p1 - q) ** 2)}
    pl = d / "pseudo_labels_round0.csv"
    if pl.exists():     # unlabelled pool, hidden labels: diagnostics only
        cov, prec, _, _ = curve(pd.read_csv(pl), lab.reset_index()[["patch_id", "tie", "unanimous", "majority_label"]])
        out["prec70"] = 100 * prec[max(1, int(round(0.7 * len(cov)))) - 1]
    return out


def paired(t, m, a, b, index):
    if a not in t[m] or b not in t[m]:
        return None
    d = (t[m][a] - t[m][b]).reindex(index).dropna()
    return d if len(d) == len(index) else len(d)


def ci(d):
    h = stats.t.ppf(0.975, len(d) - 1) * d.std(ddof=1) / np.sqrt(len(d))
    return d.mean() - h, d.mean() + h


def judge_mhist(t, a, b):
    row = {"comparison": f"{a} − {b}"}
    for m, lab in (("bal", "BA"), ("acc", "acc")):
        d = paired(t, m, a, b, pd.Index(DRAWS, name="draw"))
        if not isinstance(d, pd.Series):
            row.update({f"{lab} mean": None, f"{lab} draws": f"{d or 0}/{len(DRAWS)} runs", f"{lab} verdict": "incomplete"})
            continue
        up, (lo, hi) = int((d > 0).sum()), ci(d)
        row.update({f"{lab} mean": round(d.mean(), 2), f"{lab} draws": f"{up}/{len(d)} higher",
                    f"{lab} ci95": f"[{lo:+.2f}, {hi:+.2f}]", f"{lab} verdict": "PASS" if d.mean() >= 1.0 and up >= 4 else "no"})
    return row


def judge_gleason(t, m, a, b, all_folds=False, equivalence=False):
    idx = pd.MultiIndex.from_tuples(G_PAIRS, names=["fold", "seed"])
    row = {"comparison": f"{a} − {b}", "metric": {"bal": "BA", "prec70": "precision at 70% coverage"}[m]}
    d = paired(t, m, a, b, idx)
    if not isinstance(d, pd.Series):
        return {**row, "mean": None, "pairs": f"{d or 0}/{len(G_PAIRS)} runs", "verdict": "incomplete"}
    up, fm, (lo, hi) = int((d > 0).sum()), d.groupby(level="fold").mean(), ci(d)
    folds_ok = (fm > 0).all() if all_folds else (fm > 0).sum() >= 2
    v = "PASS" if d.mean() >= 1.0 and up >= 12 and folds_ok else "no"
    if v == "no" and equivalence and -1.0 < lo and hi < 1.0:
        v = "no effect ≥ 1 point (CI inside ±1)"
    return {**row, "mean": round(d.mean(), 2), "pairs": f"{up}/{len(d)} higher",
            "fold means": " / ".join(f"{x:+.1f}" for x in fm), "ci95": f"[{lo:+.2f}, {hi:+.2f}]", "verdict": v}


def tables(R, keys, index):
    return {m: R.pivot_table(index=index, columns="cfg", values=m) for m in R.columns if m not in ("cfg", *index)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/plan_paperlike_gleason_summary")
    out = ROOT / ap.parse_args().out
    out.mkdir(parents=True, exist_ok=True)
    md = ["# D55: pre-registered readings\n",
          "Recorded before running in ASSUMPTIONS.md (D55). Final models; votes of test and unlabelled images are used for "
          "evaluation only. Runs not yet finished show as 'incomplete'.\n"]

    # Part A
    lab = pd.read_csv(ROOT / "data/processed/mhist/labels_p10allrs/patches.csv").set_index("patch_id")
    rows = []
    for c in A_NAMES:
        for k in DRAWS:
            d = ROOT / "results" / A_SRC.get(c, "mhist_paperlike") / f"f{k}s{k}_{c}"
            if (d / "metrics.json").exists():
                rows.append({"cfg": c, "draw": k, **score_mhist(d, lab)})
    md += ["## A. MHIST, paper-like protocol (random split, 10% of all images labelled), draws 0–4\n"]
    if rows:
        R = pd.DataFrame(rows)
        R.round(4).to_csv(out / "paperlike_per_draw.csv", index=False)
        t = tables(R, A_NAMES, ["draw"])
        md += [md_table(pd.DataFrame([{"config": c, "what": w, "n": int(t["bal"][c].notna().sum()) if c in t["bal"] else 0,
                                       "acc": t["acc"][c].mean() if c in t["acc"] else None,
                                       "acc − paper HSRL": t["acc"][c].mean() - PAPER_ACC if c in t["acc"] else None,
                                       "bal acc": t["bal"][c].mean() if c in t["bal"] else None,
                                       "macro F1": t["macro_f1"][c].mean() if c in t["macro_f1"] else None,
                                       "soft Brier": t["soft_brier"][c].mean() if c in t["soft_brier"] else None}
                                      for c, w in A_NAMES.items()]).round(3), floatfmt=3), "",
               f"Paper HSRL accuracy: {PAPER_ACC}. Our test sets are random-split test sets (D43/D48), not the "
               "paper's (unknown), so the 'acc − paper' column is descriptive, not a test.\n",
               "Rule: mean ≥ +1.0 and higher in ≥ 4/5 draws, judged on BA and on accuracy separately.\n",
               md_table(pd.DataFrame([judge_mhist(t, a, b) for a, b in A_PAIRS])), ""]
    else:
        md += ["No runs yet.\n"]

    # Parts B and C
    glab = pd.read_csv(ROOT / "data/processed/gleason/p512/labels_benign-drop/patches.csv",
                       dtype={r: "Int64" for r in READERS}).set_index("patch_id")
    rows = []
    for c in G_NAMES:
        for f, s in G_PAIRS:
            d = ROOT / "results" / G_SRC.get(c, "gleason_ext") / f"f{f}s{s}_{c}"
            if (d / "metrics.json").exists():
                rows.append({"cfg": c, "fold": f, "seed": s, **score_gleason(d, glab)})
    if rows:
        R = pd.DataFrame(rows)
        R.round(5).to_csv(out / "gleason_per_run.csv", index=False)
        t = tables(R, G_NAMES, ["fold", "seed"])
        md += ["## Gleason runs: means\n", "Non-tie test patches of each fold's held-out slides; precision at 70% coverage = "
               "pseudo-label precision of the Stage II model on the top 70% of the unlabelled pool (hidden labels).\n",
               md_table(pd.DataFrame([{"config": c, "what": w, "n": int(t["bal"][c].notna().sum()) if c in t["bal"] else 0,
                                       "bal acc": t["bal"][c].mean() if c in t["bal"] else None,
                                       "acc": t["acc"][c].mean() if c in t["acc"] else None,
                                       "soft Brier": t["soft_brier"][c].mean() if c in t["soft_brier"] else None,
                                       "prec@70% cov": t["prec70"][c].mean() if c in t.get("prec70", {}) else None}
                                      for c, w in G_NAMES.items()]).round(3), floatfmt=3), ""]
        b = [judge_gleason(t, "bal", "supported_linked", "supported_permuted", all_folds=True, equivalence=True),
             judge_gleason(t, "bal", "supported_linked", "supported_counts", all_folds=True, equivalence=True),
             judge_gleason(t, "bal", "supported_permuted", "supported_counts", all_folds=True, equivalence=True),
             *[judge_gleason(t, "bal", c, "hsrl_soft") for c in ("supported_linked", "supported_permuted", "supported_counts")]]
        md += ["## B. Does reader linkage matter? (15 pairs)\n", "Linkage rows: mean ≥ +1.0, higher in ≥ 12/15 pairs and "
               "in all 3 fold means; 'no effect ≥ 1 point' if the 95% CI lies inside ±1.0. Rows against hsrl_soft: mean ≥ "
               "+1.0, ≥ 12/15 pairs, ≥ 2/3 fold means.\n", md_table(pd.DataFrame(b)), ""]
        c = [judge_gleason(t, "prec70", "drop_contradicted_linked", "hsrl_soft"),
             judge_gleason(t, "prec70", "drop_contradicted_linked", "drop_random_linked"),
             judge_gleason(t, "bal", "drop_contradicted_linked", "hsrl_soft"),
             judge_gleason(t, "bal", "drop_contradicted_linked", "drop_random_linked"),
             judge_gleason(t, "bal", "drop_contradicted_linked", "supported_linked"),
             judge_gleason(t, "prec70", "drop_contradicted_linked", "supported_linked")]
        prim = c[:2]
        credit = all(r["verdict"] == "PASS" for r in prim)
        done = all(r["verdict"] != "incomplete" for r in prim)
        md += ["## C. Removing the contradicted constraints with real reader links (plan §6)\n",
               "Primary: precision at 70% coverage, credited only if it beats both hsrl_soft and the random control "
               "(mean ≥ +1.0, ≥ 12/15 pairs, ≥ 2/3 fold means). BA by the same rule alongside.\n",
               md_table(pd.DataFrame(c)), "",
               "**Reading C:** " + ("incomplete" if not done else
                                    "credited: removing the contradicted constraints improves pseudo-label precision"
                                    if credit else "not credited") + ".\n"]
    (out / "verdict.md").write_text("\n".join(md), encoding="utf-8")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print("\n".join(md))


if __name__ == "__main__":
    main()
