"""D61 (ADDITIONAL EXPERIMENT, separate from the extension plan): VoteMatch with soft votes on the paper-like MHIST
protocol (random split, 10% of all images labelled; labels_p10allrs), draws 0-4. Pre-registered readings, recorded in
ASSUMPTIONS.md (D61) before any run. Paired with D57's paper-like FixMatch+ runs (same config, draws and seeds; only the
labelled targets differ: vote shares instead of majority labels).

  V1 (primary) accuracy, vm_soft_rs - fixmatch_plus_rs: mean >= +1.0 and higher in >= 4/5 draws.
  V2 balanced accuracy, the same rule.
  V3 the paper's 86.18% accuracy (descriptive; the paper's test set is not ours):
       "clearly above"  mean accuracy >= 87.18 and >= 4/5 draws above 86.18;
       "level with"     mean within 1.0 point of 86.18;
       otherwise "above" or "below" by the sign of the difference.
  Descriptive: soft Brier against the test vote share, accuracy and mean confidence on 4-3 images, AUROC of the model's
  uncertainty for flagging 4-3 images, predicted SSA share; FixMatch and HSRL (paper settings) on the same draws; exact
  two-sided sign-test p for every paired reading.
Test votes are used only to score.
Usage: python -I analysis/votematch_paperlike_check.py [--out results/votematch_paperlike_summary]
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from analysis.aggregate_runs import md_table  # noqa: E402
from analysis.posthoc_stats import paired  # noqa: E402

DRAWS = list(range(5))
PAPER_ACC = 86.18
LABELS = ROOT / "data" / "processed" / "mhist" / "labels_p10allrs" / "patches.csv"
SOURCES = {"vm_soft_rs": ("votematch", "f{k}s{k}_vm_soft_rs", "fixmatch"),
           "fixmatch_plus_rs": ("fixmatch_plus", "f{k}s{k}_fm_ema_cos_da_long_rs", "fixmatch"),
           "fixmatch_rs": ("mhist_paperlike", "f{k}s{k}_fixmatch_rs", "fixmatch"),
           "hsrl_rs": ("mhist_paperproto", "f{k}s{k}_hsrl_rs", "stage3")}
NAMES = {"vm_soft_rs": "VoteMatch, soft votes (D61)", "fixmatch_plus_rs": "FixMatch+ (D57)",
         "fixmatch_rs": "FixMatch (D55)", "hsrl_rs": "HSRL, paper settings (D48)"}


def preds_file(method, k):
    root, pat, tag = SOURCES[method]
    d = ROOT / "results" / root / pat.format(k=k)
    f = d / f"preds_{tag}_test.csv"
    return f if (d / "metrics.json").exists() and f.exists() else None


def score(p1, y, v, n):
    q, pred = v / n, (p1 > 0.5).astype(int)
    close = np.abs(2 * v - n) == 1                                   # 4-3 with 7 pathologists
    return {"acc": 100 * (pred == y).mean(), "bal": 100 * np.mean([(pred[y == c] == c).mean() for c in (0, 1)]),
            "soft_brier": float(np.mean((p1 - q) ** 2)), "acc_43": 100 * (pred[close] == y[close]).mean(),
            "conf_43": 100 * np.maximum(p1, 1 - p1)[close].mean(),
            "flag43_auroc": float(roc_auc_score(close, 1 - np.abs(2 * p1 - 1))), "ssa_rate": 100 * pred.mean()}


def table(lab):
    rows = []
    for m in SOURCES:
        for k in DRAWS:
            f = preds_file(m, k)
            if f is None:
                continue
            p = pd.read_csv(f)
            L = lab.loc[p.patch_id]
            rows.append({"method": m, "draw": k, **score(p.prob_1.to_numpy(), L.majority_label.to_numpy().astype(int),
                                                         L.votes_g4.to_numpy(), L.n_readers.to_numpy())})
    return pd.DataFrame(rows, columns=["method", "draw", "acc", "bal", "soft_brier", "acc_43", "conf_43", "flag43_auroc",
                                       "ssa_rate"])


def reading(R, a, b, metric, name, judged=True):
    t = R.pivot(index="draw", columns="method", values=metric).reindex(DRAWS)
    row = {"reading": name, "comparison": f"{a} − {b}", "metric": metric}
    if a not in t or b not in t or t[[a, b]].isna().any().any():
        return {**row, "verdict": "incomplete"}
    s = paired(t[a], t[b])
    ok = s["mean"] >= 1.0 and s["higher"] >= 4
    return {**row, "mean": round(s["mean"], 4 if metric == "soft_brier" else 2),
            "ci95": f"[{s['ci_lo']:+.2f}, {s['ci_hi']:+.2f}]", "higher": f"{s['higher']}/{s['n']}",
            "p": round(s["sign_p"], 4), "rule": "mean ≥ +1.0, higher in ≥ 4/5" if judged else "reported",
            "verdict": ("PASS" if ok else "no") if judged else "—"}


def paper_reading(R):
    a = R[R.method == "vm_soft_rs"].set_index("draw").reindex(DRAWS).acc
    if a.isna().any():
        return "incomplete", None
    above, m = int((a > PAPER_ACC).sum()), float(a.mean())
    if m >= PAPER_ACC + 1.0 and above >= 4:
        word = "clearly above"
    elif abs(m - PAPER_ACC) < 1.0:
        word = "level with"
    else:
        word = "above" if m > PAPER_ACC else "below"
    return word, f"mean accuracy {m:.2f}% (draws {a.min():.2f}–{a.max():.2f}; {above}/5 above {PAPER_ACC})"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/votematch_paperlike_summary")
    args = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    lab = pd.read_csv(LABELS).set_index("patch_id")
    R = table(lab)
    R.to_csv(out / "per_draw.csv", index=False, float_format="%.6f")
    S = R.groupby("method", sort=False).agg(n=("draw", "size"), acc=("acc", "mean"), acc_min=("acc", "min"),
                                            acc_max=("acc", "max"), bal=("bal", "mean"), soft_brier=("soft_brier", "mean"),
                                            acc_43=("acc_43", "mean"), conf_43=("conf_43", "mean"),
                                            flag43_auroc=("flag43_auroc", "mean"), ssa_rate=("ssa_rate", "mean"))
    S = S.rename(index=NAMES).round(3).reset_index()
    D = pd.DataFrame([reading(R, "vm_soft_rs", "fixmatch_plus_rs", "acc", "V1 (primary) accuracy"),
                      reading(R, "vm_soft_rs", "fixmatch_plus_rs", "bal", "V2 balanced accuracy"),
                      reading(R, "vm_soft_rs", "fixmatch_plus_rs", "soft_brier", "soft Brier", judged=False),
                      reading(R, "vm_soft_rs", "fixmatch_plus_rs", "conf_43", "confidence on 4–3 images", judged=False),
                      reading(R, "vm_soft_rs", "fixmatch_plus_rs", "flag43_auroc", "flags 4–3 images", judged=False),
                      reading(R, "vm_soft_rs", "hsrl_rs", "acc", "vs HSRL, paper settings", judged=False)])
    D.to_csv(out / "readings.csv", index=False)
    word, detail = paper_reading(R)
    md = ["# D61 VoteMatch (soft votes) on the paper-like MHIST protocol (additional experiment, separate from the plan)\n",
          "Pre-registered in ASSUMPTIONS.md (D61) before any run. Random split, 10% of all images labelled, draws 0–4, "
          "paired with D57's paper-like FixMatch+ (same config, draws and seeds; only the labelled targets differ). "
          "Final (EMA) models; test votes used only to score. p = exact two-sided sign test; with 5 draws the smallest "
          "possible p is 0.0625. Runs not yet finished show as 'incomplete'.\n",
          "## Methods (mean over draws)\n", md_table(S, floatfmt=3), "",
          "## Readings\n", md_table(D), "",
          "**V3, the paper's 86.18% (descriptive; the paper's test set is not ours): "
          + (f"VoteMatch is {word} it: {detail}.**\n" if detail else "incomplete.**\n")]
    (out / "verdict.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
