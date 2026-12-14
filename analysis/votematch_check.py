"""D59 (ADDITIONAL EXPERIMENT, separate from the extension plan): VoteMatch on MHIST. Pre-registered readings, recorded
in ASSUMPTIONS.md (D59) before any run. Official split, draws 0-9, paired with D57's FixMatch+ runs (same draws, seeds).

Versions: vm_soft = FixMatch+ with soft labelled targets (vote share); vm_full = vm_soft + the unsure-image term.
Primary (vm_full - FixMatch+):
  H1 non-inferiority: balanced accuracy mean >= -0.5.
  H2 vote tracking:   soft Brier against the test vote share, mean <= -0.010 and lower in >= 8/10 draws.
  The finding ("as accurate as FixMatch+, and its confidence follows the pathologists") holds when H1 and H2 hold.
  H3 (bonus):         balanced accuracy mean >= +1.0 and higher in >= 8/10.
  H2T (added 2026-12-07 before any VoteMatch result, after D58 showed that a temperature fitted on validation cuts
       FixMatch+'s soft Brier from 0.109 to 0.064 at no cost): the same rule as H2 after each run's own validation
       temperature (posthoc_check.val_temperature: validation majority labels only). Only if H2T also passes does
       VoteMatch follow the votes better than a free post-hoc fix of FixMatch+.
The same three are reported for vm_soft (secondary), and vm_full - vm_soft shows what the unsure-image term adds.
Also reported (descriptive): accuracy, AUROC of the model's uncertainty for flagging images the pathologists did not
agree on unanimously, accuracy and mean confidence on 4-3 images, predicted SSA share, spread across draws.
Test votes are used only to score.
Usage: python -I analysis/votematch_check.py [--out results/votematch_summary]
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
from analysis.posthoc_check import apply_temperature, val_temperature  # noqa: E402

DRAWS = list(range(10))
NAMES = {"vm_full": "VoteMatch (soft targets + unsure-image term)", "vm_soft": "VoteMatch, soft targets only",
         "fixmatch_plus": "FixMatch+ (D57)", "fixmatch": "FixMatch (D53)", "hsrl_soft": "HSRL, soft Stage II",
         "supervised_soft": "Supervised, soft targets"}
SOURCES = {"vm_full": [("votematch", "f{k}s{k}_vm_full")], "vm_soft": [("votematch", "f{k}s{k}_vm_soft")],
           "fixmatch_plus": [("fixmatch_plus", "f{k}s{k}_fm_ema_cos_da_long")],
           "fixmatch": [("mhist_fixmatch", "f{k}s{k}_fixmatch")],
           "hsrl_soft": [("mhist", "f{k}s{k}_hsrl_soft"), ("mhist_d10", "f{k}s{k}_hsrl_soft")],
           "supervised_soft": [("mhist", "f{k}s{k}_supervised_soft"), ("mhist_d10", "f{k}s{k}_supervised_soft")]}


def preds_file(method, k):
    for root, pat in SOURCES[method]:
        d = ROOT / "results" / root / pat.format(k=k)
        if (d / "metrics.json").exists():
            for tag in ("fixmatch", "stage3", "supervised"):
                if (d / f"preds_{tag}_test.csv").exists():
                    return d / f"preds_{tag}_test.csv"
    return None


def score(f, lab):
    p = pd.read_csv(f)
    L = lab.loc[p.patch_id]
    y, n, v = L.majority_label.to_numpy().astype(int), L.n_readers.to_numpy(), L.votes_g4.to_numpy()
    q, p1 = v / n, p.prob_1.to_numpy()
    pred = (p1 > 0.5).astype(int)
    split = (v != 0) & (v != n)                                   # not unanimous
    close = np.maximum(v, n - v) - (n - np.maximum(v, n - v)) == 1  # 4-3 with 7 readers
    unsure = 1 - np.abs(2 * p1 - 1)
    fv = Path(str(f).replace("_test.csv", "_val.csv"))
    pv = pd.read_csv(fv)
    T = val_temperature(pv.prob_1.to_numpy(), lab.loc[pv.patch_id].majority_label.to_numpy().astype(int))
    return {"soft_brier_T": float(np.mean((apply_temperature(p1, T) - q) ** 2)), "T": T,
            "bal": 100 * np.mean([(pred[y == c] == c).mean() for c in (0, 1)]), "acc": 100 * (pred == y).mean(),
            "soft_brier": float(np.mean((p1 - q) ** 2)), "flag_auroc": float(roc_auc_score(split, unsure)),
            "acc_43": 100 * (pred[close] == y[close]).mean(), "conf_43": 100 * np.maximum(p1, 1 - p1)[close].mean(),
            "ssa_rate": 100 * pred.mean()}


def table(lab):
    rows = [{"method": m, "draw": k, **score(preds_file(m, k), lab)} for m in SOURCES for k in DRAWS if preds_file(m, k)]
    return pd.DataFrame(rows, columns=["method", "draw", "bal", "acc", "soft_brier", "soft_brier_T", "T", "flag_auroc",
                                       "acc_43", "conf_43", "ssa_rate"])


def paired(R, a, b, metric):
    t = R.pivot(index="draw", columns="method", values=metric).reindex(DRAWS)
    if a not in t or b not in t or t[[a, b]].isna().any().any():
        return None
    return t[a] - t[b]


def reading(R, a, b, metric, kind, name):
    d = paired(R, a, b, metric)
    row = {"reading": name, "comparison": f"{a} − {b}", "metric": metric}
    if d is None:
        return {**row, "mean": None, "verdict": "incomplete"}
    n, h = len(d), stats.t.ppf(0.975, len(d) - 1) * d.std(ddof=1) / np.sqrt(len(d))
    up, down = int((d > 0).sum()), int((d < 0).sum())
    lower_better = metric.startswith("soft_brier")
    ok = {"noninf": d.mean() >= -0.5, "brier": d.mean() <= -0.010 and down >= 8,
          "gain": d.mean() >= 1.0 and up >= 8, "report": None}[kind]
    return {**row, "mean": round(d.mean(), 4 if lower_better else 2),
            "better": f"{down if lower_better else up}/{n}",
            "ci95": f"[{d.mean() - h:+.3f}, {d.mean() + h:+.3f}]",
            "rule": {"noninf": "mean ≥ −0.5", "brier": "mean ≤ −0.010, lower in ≥ 8/10",
                     "gain": "mean ≥ +1.0, higher in ≥ 8/10", "report": "reported"}[kind],
            "verdict": "—" if ok is None else ("PASS" if ok else "no")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/votematch_summary")
    args = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    lab = pd.read_csv(ROOT / "data/processed/mhist/labels_p10/patches.csv").set_index("patch_id")
    R = table(lab)
    R.round(4).to_csv(out / "per_draw.csv", index=False)
    S = pd.DataFrame([{"method": NAMES[m], "n": int((R.method == m).sum()), "bal acc": R[R.method == m].bal.mean(),
                       "SD": R[R.method == m].bal.std(), "worst": R[R.method == m].bal.min(),
                       "acc": R[R.method == m].acc.mean(), "soft Brier": R[R.method == m].soft_brier.mean(),
                       "soft Brier, val temp.": R[R.method == m].soft_brier_T.mean(),
                       "flag AUROC": R[R.method == m].flag_auroc.mean(), "acc 4–3": R[R.method == m].acc_43.mean(),
                       "conf 4–3": R[R.method == m].conf_43.mean(), "pred SSA %": R[R.method == m].ssa_rate.mean()}
                      for m in SOURCES]).round(3)
    rd = []
    for v, tag in (("vm_full", "primary"), ("vm_soft", "secondary")):
        rd += [reading(R, v, "fixmatch_plus", "bal", "noninf", f"H1 {tag}: non-inferior accuracy"),
               reading(R, v, "fixmatch_plus", "soft_brier", "brier", f"H2 {tag}: follows the votes"),
               reading(R, v, "fixmatch_plus", "soft_brier_T", "brier", f"H2T {tag}: follows the votes, both temperature-scaled"),
               reading(R, v, "fixmatch_plus", "bal", "gain", f"H3 {tag}: accuracy gain")]
    rd += [reading(R, "vm_full", "vm_soft", "bal", "report", "unsure-image term, accuracy"),
           reading(R, "vm_full", "vm_soft", "soft_brier", "report", "unsure-image term, soft Brier"),
           reading(R, "vm_full", "hsrl_soft", "bal", "gain", "vs HSRL soft, accuracy")]
    D = pd.DataFrame(rd)
    verdict = lambda name: D.loc[D.reading == name, "verdict"].iloc[0]  # noqa: E731
    h1, h2 = verdict("H1 primary: non-inferior accuracy"), verdict("H2 primary: follows the votes")
    h2t = verdict("H2T primary: follows the votes, both temperature-scaled")
    finding = ("incomplete" if "incomplete" in (h1, h2) else
               "HOLDS (H1 and H2 pass)" if h1 == h2 == "PASS" else "does not hold")
    finding += {"PASS": "; it also beats temperature-scaled FixMatch+ (H2T passes)",
                "no": "; but not beyond a validation temperature on FixMatch+ (H2T fails)",
                "incomplete": ""}[h2t]
    md = ["# D59 VoteMatch on MHIST (additional experiment, separate from the plan): pre-registered readings\n",
          "Recorded before running in ASSUMPTIONS.md (D59). Official split, 10 draws, paired with D57's FixMatch+. Final "
          "(EMA) models; test votes used only to score. Runs not yet finished show as 'incomplete'.\n",
          "## Methods (mean over draws)\n", md_table(S, floatfmt=3), "",
          "soft Brier: squared distance between the predicted SSA probability and the pathologists' vote share "
          "(lower = follows the votes). flag AUROC: how well the model's uncertainty picks out images the pathologists "
          "did not agree on unanimously. val temp.: after a temperature fitted on the run's validation labels. "
          "acc / conf 4–3: accuracy and mean confidence on images split 4–3.\n",
          "## Pre-registered readings\n", md_table(D), "",
          f"**Primary finding (vm_full: as accurate as FixMatch+ and follows the votes): {finding}.**\n"]
    (out / "verdict.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
