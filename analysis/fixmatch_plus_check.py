"""D57 (ADDITIONAL EXPERIMENT, separate from the extension plan): FixMatch+ on MHIST. Pre-registered selection and
readings; recorded in ASSUMPTIONS.md (D57) before any run.

--select  (post job of part `fmplus_select`): chooses the configuration on VALIDATION balanced accuracy of draws 0-4,
          official split. Only the `val` entry of each run's metrics.json is read; test predictions are never opened.
          Candidates in order of simplicity: fm_default (D53's runs) < fm_ema < fm_ema_cos < fm_ema_cos_da <
          fm_ema_cos_da_long. Rule: the simplest candidate whose mean is within 0.25 points of the best mean.
          Writes results/fixmatch_plus_summary/selected.json; writes nothing if a run is missing.
(default) readings, from saved final test predictions and the released labels and votes (evaluation only):
  R1 (primary): chosen − fm_default on the held-out draws 5-9 (never used for selection): balanced accuracy,
      PASS = mean >= +1.0 and higher in >= 4/5. All 10 draws reported (draws 0-4 helped choose, so biased upwards).
  R2: chosen − HSRL soft Stage II (official split, 10 draws; reported, rule >= +1.0 and >= 8/10).
  R3: paper-like protocol (random split, 10% of all images, draws 0-4): chosen − FixMatch (D55), BA and accuracy,
      PASS = mean >= +1.0 and >= 4/5; mean accuracy against the paper's 86.18 (descriptive, different test set).
  Also: spread across draws, worst draw, soft Brier against the vote share, predicted SSA share.
Usage: python -I analysis/fixmatch_plus_check.py [--select] [--out results/fixmatch_plus_summary]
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

ORDER = ["fm_default", "fm_ema", "fm_ema_cos", "fm_ema_cos_da", "fm_ema_cos_da_long"]
WHAT = {"fm_default": "FixMatch as run in D53 (constant lr, last-step model)", "fm_ema": "+ EMA of the weights for evaluation",
        "fm_ema_cos": "+ cosine learning-rate decay", "fm_ema_cos_da": "+ distribution alignment (labelled vote prior)",
        "fm_ema_cos_da_long": "+ twice the steps (3,600)"}
SEL_DRAWS, HELD_OUT, ALL, RS_DRAWS = range(5), range(5, 10), range(10), range(5)
MARGIN = 0.25           # simplest candidate within this many points of the best validation mean
PAPER_ACC = 86.18


def run_dir(cfg, k, rs=False):
    """Run folder of config `cfg` on draw k (rs: paper-like protocol); None if it has not finished."""
    name = f"f{k}s{k}_{cfg}"
    cands = {"fm_default": [("mhist_paperlike", f"f{k}s{k}_fixmatch_rs")] if rs else [("mhist_fixmatch", f"f{k}s{k}_fixmatch")],
             "hsrl_soft": [("mhist_paperlike", f"f{k}s{k}_hsrl_soft_rs")] if rs else [("mhist", name), ("mhist_d10", name)],
             "hsrl": [("mhist_paperproto", f"f{k}s{k}_hsrl_rs")] if rs else [("mhist", name), ("mhist_d10", name)],
             "supervised_soft": [("mhist_paperlike", f"f{k}s{k}_supervised_soft_rs")] if rs else
             [("mhist", name), ("mhist_d10", name)]}.get(cfg, [("fixmatch_plus", f"{name}_rs" if rs else name)])
    hits = [ROOT / "results" / r / n for r, n in cands if (ROOT / "results" / r / n / "metrics.json").exists()]
    return hits[0] if hits else None


def val_bal(d):
    """Validation balanced accuracy (points). Reads only the `val` entry: selection never sees the test set."""
    ev = json.load(open(d / "metrics.json"))["eval_fixmatch"]
    return 100 * ev["val"]["overall"]["bal_acc"]


def select(means):
    """The simplest candidate (ORDER) whose mean is within MARGIN of the best mean."""
    best = max(means.values())
    return next(c for c in ORDER if c in means and means[c] >= best - MARGIN)


def run_select(out):
    rows = [{"cfg": c, "draw": k, "val_bal": val_bal(run_dir(c, k))} for c in ORDER for k in SEL_DRAWS if run_dir(c, k)]
    V = pd.DataFrame(rows, columns=["cfg", "draw", "val_bal"])
    n = V.groupby("cfg").size().reindex(ORDER).fillna(0).astype(int)
    if (n < len(SEL_DRAWS)).any():
        print("selection not made: missing runs", n[n < len(SEL_DRAWS)].to_dict())
        return None
    means = V.groupby("cfg").val_bal.mean().reindex(ORDER)
    chosen = select(means.to_dict())
    out.mkdir(parents=True, exist_ok=True)
    V.round(4).to_csv(out / "selection_val.csv", index=False)
    json.dump({"cfg": chosen, "rule": f"simplest candidate within {MARGIN} points of the best mean validation balanced "
               "accuracy, official split, draws 0-4 (test never read)", "val_means": means.round(3).to_dict()},
              open(out / "selected.json", "w"), indent=2)
    print(f"selected: {chosen}\n" + means.round(2).to_string())
    return chosen


def score(d, lab):
    p = pd.read_csv(d / "preds_fixmatch_test.csv") if (d / "preds_fixmatch_test.csv").exists() else \
        pd.read_csv(next(d / f"preds_{t}_test.csv" for t in ("stage3", "supervised") if (d / f"preds_{t}_test.csv").exists()))
    L = lab.loc[p.patch_id]
    y, q, p1 = L.majority_label.to_numpy().astype(int), (L.votes_g4 / L.n_readers).to_numpy(), p.prob_1.to_numpy()
    pred = (p1 > 0.5).astype(int)
    return {"bal": 100 * np.mean([(pred[y == c] == c).mean() for c in (0, 1)]), "acc": 100 * (pred == y).mean(),
            "soft_brier": np.mean((p1 - q) ** 2), "ssa_rate": 100 * pred.mean()}


def table(cfgs, draws, lab, rs=False):
    rows = [{"cfg": c, "draw": k, **score(run_dir(c, k, rs), lab)} for c in cfgs for k in draws if run_dir(c, k, rs)]
    return pd.DataFrame(rows, columns=["cfg", "draw", "bal", "acc", "soft_brier", "ssa_rate"])


def judge(R, a, b, draws, need, metric="bal"):
    t = R.pivot(index="draw", columns="cfg", values=metric).reindex(list(draws))
    row = {"comparison": f"{a} − {b}", "metric": {"bal": "BA", "acc": "accuracy"}[metric], "draws": f"{draws[0]}–{draws[-1]}"}
    if a not in t or b not in t or t[[a, b]].isna().any().any():
        return {**row, "mean": None, "verdict": "incomplete"}
    d = t[a] - t[b]
    up, n = int((d > 0).sum()), len(d)
    h = stats.t.ppf(0.975, n - 1) * d.std(ddof=1) / np.sqrt(n)
    return {**row, "mean": round(d.mean(), 2), "higher": f"{up}/{n}", "ci95": f"[{d.mean() - h:+.2f}, {d.mean() + h:+.2f}]",
            "verdict": "PASS" if d.mean() >= 1.0 and up >= need else "no"}


def summary(R, cfgs):
    return pd.DataFrame([{"config": c, "n": int((R.cfg == c).sum()), "bal acc": R[R.cfg == c].bal.mean(),
                          "SD of BA": R[R.cfg == c].bal.std(), "worst draw": R[R.cfg == c].bal.min(),
                          "acc": R[R.cfg == c].acc.mean(), "soft Brier": R[R.cfg == c].soft_brier.mean(),
                          "predicted SSA %": R[R.cfg == c].ssa_rate.mean()} for c in cfgs]).round(3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--select", action="store_true")
    ap.add_argument("--out", default="results/fixmatch_plus_summary")
    args = ap.parse_args()
    out = ROOT / args.out
    if args.select:
        run_select(out)
        return
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    out.mkdir(parents=True, exist_ok=True)
    md = ["# D57 FixMatch+ on MHIST (additional experiment, separate from the plan): pre-registered readings\n",
          "Recorded before running in ASSUMPTIONS.md (D57). Final (or EMA) models; votes of test images are used for "
          "scoring only. Runs not yet finished show as 'incomplete'.\n"]
    sel = json.load(open(out / "selected.json")) if (out / "selected.json").exists() else None
    if sel is None:
        md.append("No configuration selected yet (part `fmplus_select` not finished).\n")
    else:
        c = sel["cfg"]
        md += ["## Selection (validation balanced accuracy, official split, draws 0–4; test not read)\n",
               md_table(pd.DataFrame([{"config": k, "what": WHAT[k], "mean val BA": v} for k, v in sel["val_means"].items()])
                        .round(2)), "", f"Rule: {sel['rule']}. **Chosen: `{c}`.**\n"]
        if c == "fm_default":
            md.append("No candidate beat D53's FixMatch on validation by the margin, so no confirmation runs were made. "
                      "D53 (official split) and D55 (paper-like protocol) are the FixMatch results.\n")
        else:
            lab = pd.read_csv(ROOT / "data/processed/mhist/labels_p10/patches.csv").set_index("patch_id")
            R = table([c, "fm_default", "hsrl_soft", "supervised_soft"], list(ALL), lab)
            R.round(4).to_csv(out / "official_per_draw.csv", index=False)
            labrs = pd.read_csv(ROOT / "data/processed/mhist/labels_p10allrs/patches.csv").set_index("patch_id")
            S = table([c, "fm_default", "hsrl", "hsrl_soft"], list(RS_DRAWS), labrs, rs=True)
            S.round(4).to_csv(out / "paperlike_per_draw.csv", index=False)
            md += ["## Official split, 10 draws\n", md_table(summary(R, [c, "fm_default", "hsrl_soft", "supervised_soft"]),
                                                            floatfmt=3), "",
                   "R1 (primary: held-out draws 5–9, PASS = mean ≥ +1.0 and ≥ 4/5) and the 10-draw view (≥ 8/10; draws "
                   "0–4 helped choose the config, so it is biased upwards). R2 against HSRL is reported.\n",
                   md_table(pd.DataFrame([judge(R, c, "fm_default", list(HELD_OUT), 4),
                                          judge(R, c, "fm_default", list(ALL), 8),
                                          judge(R, c, "hsrl_soft", list(ALL), 8),
                                          judge(R, c, "fm_default", list(HELD_OUT), 4, "acc")])), "",
                   "## Paper-like protocol (random split, 10% of all images labelled), draws 0–4\n",
                   md_table(summary(S, [c, "fm_default", "hsrl", "hsrl_soft"]), floatfmt=3), "",
                   f"`fm_default` here is D55's `fixmatch_rs`; `hsrl` is D48's `hsrl_rs`. The paper reports {PAPER_ACC}% "
                   "accuracy on a test set we do not have, so the comparison with it is descriptive.\n",
                   md_table(pd.DataFrame([judge(S, c, "fm_default", list(RS_DRAWS), 4, "acc"),
                                          judge(S, c, "fm_default", list(RS_DRAWS), 4),
                                          judge(S, c, "hsrl", list(RS_DRAWS), 4, "acc")])), ""]
    (out / "verdict.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
