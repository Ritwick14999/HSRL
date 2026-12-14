"""Pre-registered readings of D52 (Batch 19: reader models on Gleason, real vs shuffled reader identities).

From saved final test predictions (non-tie test patches of each fold's held-out slides) and the released test votes,
which are used for evaluation only. Paired with the soft-label supervised run of the same fold and seed (Batch 3),
which is the reader model with every pathologist tied to one output (tests/test_per_pathologist_d52.py).
  BA   balanced accuracy against the majority label (points)
  SB   soft Brier: mean squared difference between the predicted G4/5 probability and the G4/5 vote share q
  RLL  per-reader log loss: mean binary cross-entropy of each pathologist's predicted vote against that pathologist's
       actual test vote, over all (patch, pathologist) pairs with a vote. Shared-output models predict the same
       probability for every pathologist.
Rules (15 pairs: 3 folds x 5 seeds), fixed in ASSUMPTIONS.md D52 before running:
  BA PASS     mean >= +1.0, higher in >= 12/15 pairs, fold means positive in >= 2/3 folds
  SB BETTER   mean <= -0.010, lower in >= 12/15 pairs
  RLL BETTER  lower in >= 12/15 pairs and in all 3 fold means
Usage: python -I analysis/per_pathologist_check.py [--out results/gleason_per_pathologist_summary]
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from analysis.aggregate_runs import md_table  # noqa: E402

READERS = [f"r{k}" for k in range(1, 7)]
NEW = {f"rh_{m}_{v}": f"{'one head per pathologist' if m == 'heads' else 'shared output + per-pathologist scale, bias'}, "
                      f"{'real' if v == 'linked' else 'shuffled'} identities"
       for m in ("heads", "bias") for v in ("linked", "permuted")}
NAMES = {"supervised": "supervised, hard majority labels", "supervised_soft": "supervised, soft labels (all tied)", **NEW}
SRC = {"supervised": "main", "supervised_soft": "soft", **{c: "gleason_readers" for c in NEW}}
PAIRS = [(f, s) for f in range(3) for s in range(5)]


def run_dir(cfg, f, s):
    d = ROOT / "results" / SRC[cfg] / f"f{f}s{s}_{cfg}"
    return d if (d / "metrics.json").exists() else None


def score(d, lab):
    p = pd.read_csv(next(d.glob("preds_reader_heads_test.csv"), d / "preds_supervised_test.csv"))
    L = lab.loc[p.patch_id]
    ok = ~L.tie.astype(bool).to_numpy()
    y, q, p1 = L.majority_label.to_numpy()[ok].astype(int), L.q.to_numpy()[ok], p.prob_1.to_numpy()[ok]
    pred, una = (p1 > 0.5).astype(int), L.unanimous.astype(bool).to_numpy()[ok]
    out = {"bal": 100 * np.mean([(pred[y == c] == c).mean() for c in (0, 1)]), "acc": 100 * (pred == y).mean(),
           "soft_brier": np.mean((p1 - q) ** 2), "brier": np.mean((p1 - y) ** 2), "auroc": roc_auc_score(y, p1),
           "acc_split": 100 * (pred[~una] == y[~una]).mean(), "acc_unanimous": 100 * (pred[una] == y[una]).mean()}
    V = L[READERS].to_numpy(dtype=float)                                  # test votes: evaluation only
    pr = d / "preds_readers_test.csv"
    P = (pd.read_csv(pr).set_index("patch_id").loc[p.patch_id, [f"p_{r}" for r in READERS]].to_numpy()
         if pr.exists() else np.repeat(p.prob_1.to_numpy()[:, None], len(READERS), 1)).clip(1e-6, 1 - 1e-6)
    has = ~np.isnan(V)
    ll = -(V * np.log(P) + (1 - V) * np.log(1 - P))
    out["rll"] = float(ll[has].mean())
    out.update({f"rll_{r}": float(ll[has[:, i], i].mean()) if has[:, i].any() else np.nan for i, r in enumerate(READERS)})
    return out


def judge(t, a, b):
    row = {"comparison": f"{a} − {b}"}
    idx = pd.MultiIndex.from_tuples(PAIRS, names=["fold", "seed"])
    for m, lab in (("bal", "BA"), ("soft_brier", "SB"), ("rll", "RLL")):
        d = (t[m][a] - t[m][b]).reindex(idx).dropna()
        if len(d) < len(PAIRS):
            row.update({f"{lab} mean": None, f"{lab}": f"{len(d)}/{len(PAIRS)} pairs", f"{lab} verdict": "incomplete"})
            continue
        n, fm = len(d), d.groupby(level="fold").mean()
        h = stats.t.ppf(0.975, n - 1) * d.std(ddof=1) / np.sqrt(n)
        if m == "bal":
            up = int((d > 0).sum())
            v = "PASS" if d.mean() >= 1.0 and up >= 12 and (fm > 0).sum() >= 2 else "no"
            row.update({"BA mean": round(d.mean(), 2), "BA": f"{up}/{n} higher; folds {' / '.join(f'{x:+.1f}' for x in fm)}",
                        "BA ci95": f"[{d.mean() - h:+.2f}, {d.mean() + h:+.2f}]", "BA verdict": v})
        elif m == "soft_brier":
            low = int((d < 0).sum())
            row.update({"SB mean": round(d.mean(), 4), "SB": f"{low}/{n} lower",
                        "SB verdict": "BETTER" if d.mean() <= -0.010 and low >= 12 else "no"})
        else:
            low = int((d < 0).sum())
            row.update({"RLL mean": round(d.mean(), 4), "RLL": f"{low}/{n} lower; folds {' / '.join(f'{x:+.3f}' for x in fm)}",
                        "RLL verdict": "BETTER" if low >= 12 and (fm < 0).all() else "no"})
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/gleason_per_pathologist_summary")
    out = ROOT / ap.parse_args().out
    out.mkdir(parents=True, exist_ok=True)
    lab = pd.read_csv(ROOT / "data/processed/gleason/p512/labels_benign-drop/patches.csv",
                      dtype={r: "Int64" for r in READERS}).set_index("patch_id")
    cfgs = list(NAMES)
    rows, bias = [], []
    for c in cfgs:
        for f, s in PAIRS:
            d = run_dir(c, f, s)
            if d is None:
                continue
            rows.append({"cfg": c, "fold": f, "seed": s, **score(d, lab)})
            rm = json.load(open(d / "metrics.json")).get("reader_model", {})
            if "bias" in rm:
                bias += [{"cfg": c, "fold": f, "seed": s, "reader": r, "bias": b, "scale": a, "labelled votes": n}
                         for r, b, a, n in zip(rm["readers"], rm["bias"], rm["scale"], rm["votes_per_reader"])]
    R = pd.DataFrame(rows)
    R.round(5).to_csv(out / "readers_per_run.csv", index=False)
    t = {m: R.pivot_table(index=["fold", "seed"], columns="cfg", values=m).reindex(columns=cfgs)
         for m in R.columns if m not in ("cfg", "fold", "seed")}
    md = ["# D52: reader models on Gleason, real vs shuffled reader identities (pre-registered readings)\n",
          "Non-tie test patches of each fold's held-out slides; 15 pairs (3 folds × 5 seeds). BA = balanced accuracy "
          "(points). SB = soft Brier against the G4/5 vote share. RLL = per-reader log loss against each pathologist's own "
          "test vote (test votes: evaluation only). Rules (ASSUMPTIONS.md D52): BA PASS = mean ≥ +1.0, higher in ≥ 12/15 "
          "pairs and in ≥ 2/3 fold means; SB BETTER = mean ≤ −0.010 and lower in ≥ 12/15; RLL BETTER = lower in ≥ 12/15 "
          "and in all 3 fold means.\n", "## Means over runs\n"]
    means = pd.DataFrame([{"config": c, "what": NAMES[c], "n": int(t["bal"][c].notna().sum()),
                           **{lab: t[m][c].mean() for m, lab in (("bal", "bal acc"), ("acc", "acc"), ("acc_split", "acc split"),
                                                                 ("acc_unanimous", "acc unanimous"), ("auroc", "AUROC"),
                                                                 ("brier", "Brier"), ("soft_brier", "soft Brier"),
                                                                 ("rll", "per-reader log loss"))}} for c in cfgs])
    md += [md_table(means.round(3), floatfmt=3), ""]

    def section(title, pairs, reading):
        res = [judge(t, a, b) for a, b in pairs]
        md.extend([f"## {title}\n", md_table(pd.DataFrame(res)), "", f"**Reading:** {reading(res)}\n"])

    v = lambda r, k: r[f"{k} verdict"]
    section("R1 reader models vs soft-label training (all pathologists tied)",
            [("rh_heads_linked", "supervised_soft"), ("rh_bias_linked", "supervised_soft"), ("rh_heads_linked", "supervised")],
            lambda res: "; ".join(f"{r['comparison']}: BA {v(r, 'BA')}, SB {v(r, 'SB')}" for r in res) +
                        ". A reader model beats soft-label training only with a BA PASS.")
    section("R2 does reader identity matter? (real vs shuffled identities, same model)",
            [("rh_heads_linked", "rh_heads_permuted"), ("rh_bias_linked", "rh_bias_permuted")],
            lambda res: "; ".join(f"{r['comparison']}: BA {v(r, 'BA')}, RLL {v(r, 'RLL')}" for r in res) +
                        ". Linkage helps diagnosis only with a BA PASS; it helps predict individual pathologists only "
                        "with RLL BETTER.")
    section("R3 shuffled identities vs the tied model (does the extra capacity alone matter?)",
            [("rh_heads_permuted", "supervised_soft"), ("rh_bias_permuted", "supervised_soft")],
            lambda res: "; ".join(f"{r['comparison']}: BA {v(r, 'BA')}, SB {v(r, 'SB')}" for r in res) + ".")
    if bias:
        B = pd.DataFrame(bias)
        bt = B.groupby(["cfg", "reader"]).agg(bias=("bias", "mean"), bias_sd=("bias", "std"), scale=("scale", "mean"),
                                              votes=("labelled votes", "mean")).reset_index()
        md += ["## R4 learned per-pathologist bias (bias models; mean over 15 runs)\n",
               "Expected before running: with real identities Map1 (r1) gets the largest G4/5 bias (§8: Map1 grades up), "
               "and with shuffled identities the biases move together.\n",
               md_table(bt.pivot(index="reader", columns="cfg", values="bias").reset_index().round(3), floatfmt=3), "",
               md_table(bt.round(3), floatfmt=3), ""]
    pr = pd.DataFrame([{"config": c, **{r: t[f"rll_{r}"][c].mean() for r in READERS}} for c in cfgs])
    md += ["## Per-reader log loss by pathologist (mean over runs; lower = predicts that pathologist's votes better)\n",
           md_table(pr.round(4), floatfmt=4), ""]
    (out / "verdict.md").write_text("\n".join(md), encoding="utf-8")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print("\n".join(md))


if __name__ == "__main__":
    main()
