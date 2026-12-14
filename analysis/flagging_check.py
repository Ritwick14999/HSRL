"""ADDITIONAL ANALYSIS (not part of the professor's plan; D60 part B, no training): does a model's uncertainty pick out
the images the pathologists disagree on, and how often does it agree with a pathologist panel?

Chosen after the D59 results were known (exploratory, not pre-registered). Reads the saved MHIST test predictions of
D53 FixMatch, D57 FixMatch+, D59 VoteMatch and, as references, HSRL soft Stage II and soft-label supervised training
(official split, draws 0-9). Test votes are used only to score. Never writes into run folders.

Writes results/flagging_summary/:
  per_draw.csv     per method and draw: accuracy, balanced accuracy, flag AUROC (4-3 images; any disputed image),
                   accuracy on the 80% most confident images, agreement with the other six pathologists
  paired.csv       VoteMatch (soft targets) and others minus FixMatch+, paired over draws, with sign-test p
  examples.csv     the example test images shown on the slide (selection rule below) and each model's P(SSA)
  summary.json     means per method and the single-pathologist reference (read by the deck build script)
  report.md

Flag AUROC: how well 1 - confidence (confidence = max class probability) ranks disputed images above the others.
A temperature T > 0 rescales every logit by 1/T, which keeps the order of |logit| and so of the confidence: the AUROC
is unchanged by temperature scaling (checked numerically below).

Example images (one per group: 7-0 HP, 7-0 SSA, a 4-3 or 3-4 split), shown as one trained model per method, draw 0
(the first draw, not chosen for effect). Among the group's images that both models answer with the pathologists'
majority (the common case: about 90% of 7-0 images and 61% of 4-3 images), the image whose pair (confidence of
FixMatch+, confidence of VoteMatch soft), confidence = the probability of the model's own answer, is closest to that
subset's mean pair. A typical image, not a best case. (P(SSA) itself is not used: on split images models lean either
way, so its group mean sits near 0.5 and would pick an image where both models happen to be unsure.) The 10-draw mean
P(SSA) is listed beside it.

Usage: python -I analysis/flagging_check.py
"""
import io
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from analysis.posthoc_stats import fmt_p, mhist_test_votes, paired, panel_agreement, pathologist_agreement  # noqa: E402

R = ROOT / "results"
OUT = R / "flagging_summary"
METHODS = {   # name: (run folder for draws 0-4, run folder for draws 5-9, run name pattern, predictions file)
    "vm_soft": ("votematch", "votematch", "f{d}s{d}_vm_soft", "preds_fixmatch_test.csv"),
    "vm_full": ("votematch", "votematch", "f{d}s{d}_vm_full", "preds_fixmatch_test.csv"),
    "fixmatch_plus": ("fixmatch_plus", "fixmatch_plus", "f{d}s{d}_fm_ema_cos_da_long", "preds_fixmatch_test.csv"),
    "fixmatch": ("mhist_fixmatch", "mhist_fixmatch", "f{d}s{d}_fixmatch", "preds_fixmatch_test.csv"),
    "hsrl_soft": ("mhist", "mhist_d10", "f{d}s{d}_hsrl_soft", "preds_stage3_test.csv"),
    "supervised_soft": ("mhist", "mhist_d10", "f{d}s{d}_supervised_soft", "preds_supervised_test.csv"),
}
LABELS = {"vm_soft": "VoteMatch, soft targets", "vm_full": "VoteMatch, + unsure-image term", "fixmatch_plus": "FixMatch+",
          "fixmatch": "FixMatch", "hsrl_soft": "HSRL, soft Stage II", "supervised_soft": "supervised, soft targets"}


def load(method, draw, votes):
    a, b, pat, fname = METHODS[method]
    f = R / (a if draw < 5 else b) / pat.format(d=draw) / fname
    return pd.read_csv(f).set_index("patch_id").join(votes, how="inner")


def scores(p):
    p1, k = p.prob_1.values, p.k.values
    y, pred = (k >= 4).astype(int), (p1 >= 0.5).astype(int)
    conf = np.maximum(p1, 1 - p1)
    split43, disputed = np.isin(k, [3, 4]).astype(int), ((k > 0) & (k < 7)).astype(int)
    top = np.argsort(-conf, kind="stable")[: int(0.8 * len(conf))]
    rec = [float((pred[y == c] == c).mean()) for c in (0, 1)]
    return dict(n=len(p), acc=100 * float((pred == y).mean()), bal_acc=100 * float(np.mean(rec)),
                flag43_auroc=float(roc_auc_score(split43, -conf)), flag_disputed_auroc=float(roc_auc_score(disputed, -conf)),
                acc_top80=100 * float((pred[top] == y[top]).mean()), panel=100 * panel_agreement(k, pred),
                conf43=100 * float(conf[split43 == 1].mean()))


def main():
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    votes = mhist_test_votes()
    rows, probs = [], {}
    for m in METHODS:
        for d in range(10):
            p = load(m, d, votes)
            assert len(p) == len(votes), f"{m} draw {d}: {len(p)} of {len(votes)} test images"
            rows.append(dict(method=m, draw=d, **scores(p)))
            probs[(m, d)] = p.prob_1
    per = pd.DataFrame(rows)
    per.to_csv(OUT / "per_draw.csv", index=False, float_format="%.6f")

    # temperature invariance of the flag AUROC (FixMatch+, every draw)
    worst = 0.0
    for d in range(10):
        p = load("fixmatch_plus", d, votes)
        z = np.log(np.clip(p.prob_1.values, 1e-7, 1)) - np.log(np.clip(p.prob_0.values, 1e-7, 1))
        base = roc_auc_score(np.isin(p.k.values, [3, 4]), -np.abs(z))
        for T in (2.0, 4.0, 8.0):   # softening, as validation temperature scaling does here (T about 4)
            q = 1 / (1 + np.exp(-z / T))
            worst = max(worst, abs(roc_auc_score(np.isin(p.k.values, [3, 4]), -np.maximum(q, 1 - q)) - base))

    # paired comparisons against FixMatch+
    w = per.pivot(index="draw", columns="method")
    prs = []
    for m in ("vm_soft", "vm_full", "fixmatch", "hsrl_soft", "supervised_soft"):
        for col in ("flag43_auroc", "flag_disputed_auroc", "acc_top80", "panel", "acc", "bal_acc"):
            prs.append(dict(method=m, versus="fixmatch_plus", metric=col, **paired(w[col][m], w[col]["fixmatch_plus"])))
    pr = pd.DataFrame(prs)
    pr.to_csv(OUT / "paired.csv", index=False, float_format="%.6f")

    # example images
    d0 = pd.DataFrame({m: probs[(m, 0)] for m in ("fixmatch_plus", "vm_soft")}).join(votes)
    mean_p = pd.DataFrame({m: pd.concat([probs[(m, d)] for d in range(10)], axis=1).mean(axis=1)
                           for m in ("fixmatch_plus", "vm_soft")})
    ex = []
    conf0 = d0[["fixmatch_plus", "vm_soft"]].apply(lambda c: np.maximum(c, 1 - c))
    maj = (d0.k >= 4).astype(int)
    both_majority = ((d0.fixmatch_plus >= 0.5).astype(int) == maj) & ((d0.vm_soft >= 0.5).astype(int) == maj)
    for group, grp in (("7-0 HP", d0.k == 0), ("7-0 SSA", d0.k == 7), ("4-3 split", d0.k.isin([3, 4]))):
        sel = grp & both_majority
        g, c = d0[sel], conf0[sel]
        centre = c.mean()
        dist = np.sqrt(((c - centre) ** 2).sum(axis=1))
        pid = dist.sort_values(kind="stable").index[0]
        ex.append(dict(group=group, n_in_group=int(grp.sum()), n_both_majority=int(sel.sum()), patch_id=pid, ssa_votes=int(g.loc[pid, "k"]),
                       fixmatch_plus_p_ssa=float(g.loc[pid, "fixmatch_plus"]), vm_soft_p_ssa=float(g.loc[pid, "vm_soft"]),
                       fixmatch_plus_conf=float(c.loc[pid, "fixmatch_plus"]), vm_soft_conf=float(c.loc[pid, "vm_soft"]),
                       group_mean_conf_fixmatch_plus=float(centre.fixmatch_plus),
                       group_mean_conf_vm_soft=float(centre.vm_soft),
                       mean10_fixmatch_plus=float(mean_p.loc[pid, "fixmatch_plus"]),
                       mean10_vm_soft=float(mean_p.loc[pid, "vm_soft"])))
    ex = pd.DataFrame(ex)
    ex.to_csv(OUT / "examples.csv", index=False, float_format="%.6f")

    ref = 100 * pathologist_agreement(votes.k.values)
    L = ["# ADDITIONAL ANALYSIS (not part of the professor's plan): flagging disputed images and agreement with a "
         "pathologist panel (D60 part B)", "",
         "> Separate from the professor's plan (SEPARATION RULE). No training. Chosen after the D59 results were known: "
         "exploratory, not pre-registered. MHIST official split, draws 0–9, final models; test votes used only to "
         "score. p = two-sided exact sign test over the 10 paired draws.", "",
         f"Temperature check: largest change of the 4–3 flag AUROC under T = 2, 4, 8 (FixMatch+, 10 draws): {worst:.2e}.",
         "", "## Means over 10 draws", "",
         "| method | acc | bal acc | flags 4–3 images (AUROC) | flags any disputed image (AUROC) | acc, most confident 80% | "
         "agrees with the other six pathologists | mean confidence on 4–3 |", "|---|---|---|---|---|---|---|---|"]
    for m, g in per.groupby("method", sort=False):
        L.append(f"| {LABELS[m]} | {g.acc.mean():.1f} | {g.bal_acc.mean():.1f} | {g.flag43_auroc.mean():.3f} | "
                 f"{g.flag_disputed_auroc.mean():.3f} | {g.acc_top80.mean():.1f} | {g.panel.mean():.1f} | {g.conf43.mean():.1f} |")
    L.append(f"| a single pathologist (vs the other six) | | | | | | {ref:.1f} | |")
    L += ["", "## Paired against FixMatch+ (10 draws)", "", "| method | metric | Δ | 95% CI | higher | p |",
          "|---|---|---|---|---|---|"]
    for r in pr.itertuples():
        L.append(f"| {LABELS[r.method]} | {r.metric} | {r.mean:+.3f} | [{r.ci_lo:+.3f}, {r.ci_hi:+.3f}] | "
                 f"{r.higher}/{r.n} | {fmt_p(r.sign_p)} |")
    L += ["", "## Example images (draw 0 models; typical, by the rule in the script header)", "",
          "| group | images in group | both models give the majority answer | image | SSA votes of 7 | FixMatch+ P(SSA) | VoteMatch P(SSA) | FixMatch+ confidence | "
          "VoteMatch confidence | group mean confidence FixMatch+ / VoteMatch | 10-draw mean P(SSA) FixMatch+ / VoteMatch |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in ex.itertuples():
        L.append(f"| {r.group} | {r.n_in_group} | {r.n_both_majority} | {r.patch_id} | {r.ssa_votes} | {r.fixmatch_plus_p_ssa:.3f} | "
                 f"{r.vm_soft_p_ssa:.3f} | {r.fixmatch_plus_conf:.3f} | {r.vm_soft_conf:.3f} | "
                 f"{r.group_mean_conf_fixmatch_plus:.3f} / {r.group_mean_conf_vm_soft:.3f} | "
                 f"{r.mean10_fixmatch_plus:.3f} / {r.mean10_vm_soft:.3f} |")
    summary = dict(pathologist_reference=round(ref, 3), temperature_check_max_change=float(worst),
                   means={m: {k: round(float(g[k].mean()), 4) for k in ("acc", "bal_acc", "flag43_auroc",
                                                                       "flag_disputed_auroc", "acc_top80", "panel", "conf43")}
                          for m, g in per.groupby("method", sort=False)})
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")
    (OUT / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
