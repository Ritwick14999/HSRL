"""Pre-registered reading of Batch 15 (D48): can any protocol reproduce the paper's MHIST numbers?
Written before any Batch 15 run finished; the thresholds below are not to be changed after seeing results.

Paper (Table 2 / Table 4, MHIST, 10% labels unless stated, test accuracy %):
  HSRL 86.18, HSRL w/o Stage I 81.17, HSRL triplet only 83.42, supervised 100% 86.0.

Conditions (5 draws, seed = draw, Batch 6 settings otherwise; run folders below):
  official  our main protocol (Batch 6), reference only
  A_rs      random image-level split (D43 test sets) + 10% of ALL images labelled (315)
  B_rs      A_rs runs, epoch with the highest TEST accuracy (invalid selection; an upper bound)
  C_rs      A_rs + the test images (pixels only) in Stage III's unlabelled pool (transductive)
  A_off     official split + 10% of all images labelled (D41 runs + the two ablations from Batch 15)
  C_off     A_off + the test images in Stage III's unlabelled pool
Supervised training uses no unlabelled data, so its C values are its A values. Supervised runs were not logged per
epoch; their B value is at least their A value (the last epoch is one of the candidates), shown as a lower bound.

Reading (accuracy, mean over the 5 draws):
  1. A configuration MATCHES the paper if |mean - paper| <= 2.0 points (about 2 standard errors of a 5-draw mean at
     the draw SD we see, about 2; about twice the paper's own +-0.94).
  2. A condition reproduces the paper's 10% TABLE if HSRL, w/o Stage I and triplet only all match; the FULL PATTERN
     if supervised 100% matches as well; the HEADLINE ONLY if HSRL matches but the 10% table does not.
  3. A: a legitimate (unreported) protocol is consistent with the paper. Only B or C: the paper's numbers are
     consistent only with using the test set. None: no tested protocol reproduces them.
Secondary: paired differences (HSRL - w/o Stage I, HSRL - triplet, supervised 100% - HSRL, HSRL - supervised 10%)
against the paper's (+5.0, +2.8, -0.2, not reported); macro F1; share of test images pseudo-labelled in C; checks that
Stage I and Stage II are unchanged by the transductive pool.

Usage: python -I analysis/paper_protocol_check.py   (writes results/mhist_paper_protocol_summary/verdict.md)
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "results"
OUT = R / "mhist_paper_protocol_summary"
DRAWS = range(5)
TOL = 2.0
PAPER = {"hsrl": 86.18, "no_stage1": 81.17, "triplet": 83.42, "sup100": 86.0}
PAPER_F1 = {"hsrl": 83.98, "no_stage1": 75.65, "triplet": 80.48, "sup100": 84.1}
CFGS = ["hsrl", "no_stage1", "triplet", "sup10", "sup100"]
NAMES = {"hsrl": "HSRL", "no_stage1": "w/o Stage I", "triplet": "triplet only", "sup10": "supervised 10%",
         "sup100": "supervised 100%"}
PP = "mhist_paperproto"
# condition -> config -> (root, run cfg name, mode); mode: final | best_test | lower_bound (final, shown as >=)
SRC = {
    "official": {"hsrl": ("mhist", "hsrl"), "no_stage1": ("mhist", "hsrl_no_stage1"), "triplet": ("mhist", "hsrl_triplet"),
                 "sup10": ("mhist", "supervised"), "sup100": ("mhist", "supervised_full")},
    "A_rs": {"hsrl": (PP, "hsrl_rs"), "no_stage1": (PP, "no_stage1_rs"), "triplet": (PP, "triplet_rs"),
             "sup10": (PP, "supervised_rs"), "sup100": ("mhist_randsplit", "supervised_full")},
    "C_rs": {"hsrl": (PP, "hsrl_rs_tr"), "no_stage1": (PP, "no_stage1_rs_tr"), "triplet": (PP, "triplet_rs_tr"),
             "sup10": (PP, "supervised_rs"), "sup100": ("mhist_randsplit", "supervised_full")},
    "A_off": {"hsrl": ("mhist_protocol", "hsrl_all10"), "no_stage1": (PP, "no_stage1_all10"),
              "triplet": (PP, "triplet_all10"), "sup10": ("mhist_protocol", "supervised_all10"),
              "sup100": ("mhist", "supervised_full")},
    "C_off": {"hsrl": (PP, "hsrl_all10_tr"), "no_stage1": (PP, "no_stage1_all10_tr"), "triplet": (PP, "triplet_all10_tr"),
              "sup10": ("mhist_protocol", "supervised_all10"), "sup100": ("mhist", "supervised_full")},
}
SRC["B_rs"] = {c: (*SRC["A_rs"][c], "best_test" if c in ("hsrl", "no_stage1", "triplet") else "lower_bound")
               for c in CFGS}
ORDER = ["official", "A_rs", "B_rs", "C_rs", "A_off", "C_off"]
DESC = {"official": "official split, 10% of train (our protocol)", "A_rs": "random split, 10% of all images",
        "B_rs": "A_rs, epoch picked on the test set", "C_rs": "A_rs + test images in the unlabelled pool",
        "A_off": "official split, 10% of all images", "C_off": "A_off + test images in the unlabelled pool"}


def run_dir(root, cfg, k):
    return R / root / f"f{k}s{k}_{cfg}"


def score(root, cfg, k, mode="final"):
    """(acc, macro_f1) in % for draw k, or None if the run has not finished."""
    d = run_dir(root, cfg, k)
    if not (d / "metrics.json").exists():
        return None
    if mode == "best_test":
        e = pd.read_csv(d / "epoch_eval.csv")
        b = e.iloc[e.test_acc[::-1].idxmax()]
        return 100 * b.test_acc, 100 * b.test_macro_f1
    m = json.load(open(d / "metrics.json"))
    ev = (m.get("eval_stage3") or m["eval_supervised"])["test"]["overall"]
    return 100 * ev["acc"], 100 * ev["macro_f1"]


def collect():
    rows = []
    for cond in ORDER:
        for c in CFGS:
            root, cfg, *mode = SRC[cond][c]
            mode = mode[0] if mode else "final"
            for k in DRAWS:
                s = score(root, cfg, k, "best_test" if mode == "best_test" else "final")
                if s is not None:
                    rows.append({"condition": cond, "config": c, "draw": k, "acc": s[0], "f1": s[1],
                                 "lower_bound": mode == "lower_bound", "source": f"{root}/f{k}s{k}_{cfg}"})
    return pd.DataFrame(rows)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None


def checks():
    """Transductive pool changes only Stage III: Stage I weights and Stage II test predictions must equal A's."""
    out = []
    pairs = [(("hsrl_rs", PP), ("hsrl_rs_tr", PP)), (("triplet_rs", PP), ("triplet_rs_tr", PP)),
             (("hsrl_all10", "mhist_protocol"), ("hsrl_all10_tr", PP)), (("triplet_all10", PP), ("triplet_all10_tr", PP))]
    for (a, ra), (c, rc) in pairs:
        for k in DRAWS:
            da, dc = run_dir(ra, a, k), run_dir(rc, c, k)
            if (dc / "metrics.json").exists() and (da / "metrics.json").exists():
                out.append({"check": f"Stage I weights {c} = {a}", "draw": k,
                            "same": sha(da / "model_stage1.pt") == sha(dc / "model_stage1.pt")})
    for a, ra, c in [("hsrl_rs", PP, "hsrl_rs_tr"), ("no_stage1_rs", PP, "no_stage1_rs_tr"),
                     ("triplet_rs", PP, "triplet_rs_tr"), ("hsrl_all10", "mhist_protocol", "hsrl_all10_tr"),
                     ("no_stage1_all10", PP, "no_stage1_all10_tr"), ("triplet_all10", PP, "triplet_all10_tr")]:
        for k in DRAWS:
            fa, fc = run_dir(ra, a, k) / "preds_stage2_test.csv", run_dir(PP, c, k) / "preds_stage2_test.csv"
            if fa.exists() and fc.exists() and (run_dir(PP, c, k) / "metrics.json").exists():
                pa, pc = pd.read_csv(fa), pd.read_csv(fc)
                same = pa.patch_id.equals(pc.patch_id) and np.allclose(pa.filter(like="prob_"), pc.filter(like="prob_"),
                                                                       atol=1e-6)
                out.append({"check": f"Stage II test predictions {c} = {a}", "draw": k, "same": bool(same)})
    return pd.DataFrame(out, columns=["check", "draw", "same"])


def test_share():
    """C runs: share of the test images that Stage III accepted as pseudo-labels, and their precision against the
    hidden majority labels (diagnostic only; the labels never entered training)."""
    patches = pd.read_csv(ROOT / "data/processed/mhist/labels_p10all_tr/patches.csv")[["patch_id", "majority_label"]]
    rows = []
    for c in [f"{x}_rs_tr" for x in ("hsrl", "no_stage1", "triplet")] + [f"{x}_all10_tr" for x in ("hsrl", "no_stage1", "triplet")]:
        for k in DRAWS:
            d = run_dir(PP, c, k)
            if not (d / "metrics.json").exists():
                continue
            label_set = "labels_p10allrs_tr" if c.endswith("_rs_tr") else "labels_p10all_tr"
            test_ids = set(pd.read_csv(ROOT / "data/processed/mhist" / label_set / "folds" / f"fold{k}" / "test.csv").patch_id)
            pl = pd.read_csv(d / "pseudo_labels_round0.csv")
            t = pl[pl.patch_id.isin(test_ids)].merge(patches, on="patch_id")
            acc = t[t.accepted == 1]
            rows.append({"run": c, "draw": k, "test_accepted": len(acc) / len(t),
                         "test_pseudo_precision": (acc.pseudo == acc.majority_label).mean() if len(acc) else np.nan,
                         "pool_accepted": pl.accepted.mean()})
    return pd.DataFrame(rows)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    df = collect()
    df.to_csv(OUT / "verdict_per_run.csv", index=False)
    md = ["# Batch 15 (D48): can any protocol reproduce the paper's MHIST numbers?\n",
          f"Test accuracy in %, mean ± std over draws (n = runs found). A configuration matches the paper if its mean "
          f"is within {TOL} points of the paper's (pre-registered, D48). '≥' = lower bound (run not logged per epoch).\n"]
    summ, verdicts = [], []
    for cond in ORDER:
        g = df[df.condition == cond]
        row = {"condition": cond, "protocol": DESC[cond]}
        match, complete = {}, True
        for c in CFGS:
            x = g[g.config == c]
            if len(x) < len(DRAWS):
                complete = False
            if not len(x):
                row[NAMES[c]] = "–"
                continue
            m, sd = x.acc.mean(), x.acc.std(ddof=1) if len(x) > 1 else 0.0
            lb = bool(x.lower_bound.any())
            if c in PAPER:      # a lower bound can only rule a match out (true value >= shown value)
                match[c] = (False if m - PAPER[c] > TOL else None) if lb else bool(abs(m - PAPER[c]) <= TOL)
            mark = "" if c not in PAPER else (" ✓" if match[c] else (" ✗" if match[c] is False else " ?"))
            row[NAMES[c]] = f"{'≥ ' if lb else ''}{m:.1f} ± {sd:.1f} (n={len(x)}){mark}"
        summ.append(row)
        table = all(match.get(c) for c in ("hsrl", "no_stage1", "triplet"))
        full = table and match.get("sup100") is True
        head = bool(match.get("hsrl")) and not table
        v = ("FULL PATTERN" if full else "10% TABLE (supervised 100% not matched)" if table else
             "HEADLINE ONLY (HSRL matches, ablations do not)" if head else "NO MATCH")
        verdicts.append({"condition": cond, "complete": complete, "verdict": v})
    md += ["| condition | protocol | " + " | ".join(NAMES[c] for c in CFGS) + " |",
           "|---|---|" + "---|" * len(CFGS)]
    md += ["| " + " | ".join(str(r[k]) for k in ["condition", "protocol", *[NAMES[c] for c in CFGS]]) + " |" for r in summ]
    md += ["| paper | | " + " | ".join(f"{PAPER[c]:.2f}" if c in PAPER else "–" for c in CFGS) + " |", ""]
    md += ["## Verdicts (pre-registered rule)\n", "| condition | all runs in | verdict |", "|---|---|---|"]
    md += [f"| {v['condition']} | {'yes' if v['complete'] else 'NO (partial)'} | {v['verdict']} |" for v in verdicts]
    # rule 3 is about reproducing the 10% table (rule 2); a headline-only match is reported but not counted
    ok = lambda v: v["verdict"].startswith(("FULL PATTERN", "10% TABLE"))
    legit = [v["condition"] for v in verdicts if v["condition"] in ("A_rs", "A_off") and ok(v)]
    test_use = [v["condition"] for v in verdicts if v["condition"] in ("B_rs", "C_rs", "C_off") and ok(v)]
    head_only = [v["condition"] for v in verdicts if v["verdict"].startswith("HEADLINE")]
    md += ["", "Reading (rule 3): " + ("a legitimate protocol (" + ", ".join(legit) + ") reproduces the paper's 10% table "
           "at the level shown." if legit else "only the test-set conditions (" + ", ".join(test_use) + ") reproduce the "
           "paper's 10% table at the level shown." if test_use else "no tested protocol reproduces the paper's 10% table.")
           + (" Headline only (HSRL within the tolerance, ablations not): " + ", ".join(head_only) + "." if head_only else "")
           + "\n"]
    # paired differences within condition (same draw)
    pw = df.pivot_table(index=["condition", "draw"], columns="config", values="acc")
    diffs = [("HSRL − w/o Stage I", "hsrl", "no_stage1", "+5.0"), ("HSRL − triplet only", "hsrl", "triplet", "+2.8"),
             ("supervised 100% − HSRL", "sup100", "hsrl", "−0.2"), ("HSRL − supervised 10%", "hsrl", "sup10", "–")]
    md += ["## Paired differences (accuracy points, same draw; mean, draws positive)\n",
           "| condition | " + " | ".join(d[0] for d in diffs) + " |", "|---|" + "---|" * len(diffs)]
    for cond in ORDER:
        if cond not in pw.index.get_level_values(0):
            continue
        p = pw.loc[cond]
        cells = []
        for _, a, b, _ in diffs:
            if a in p and b in p and (p[a] - p[b]).notna().any():
                d = (p[a] - p[b]).dropna()
                cells.append(f"{d.mean():+.1f} ({int((d > 0).sum())}/{len(d)})")
            else:
                cells.append("–")
        md.append(f"| {cond} | " + " | ".join(cells) + " |")
    md.append("| paper | " + " | ".join(d[3] for d in diffs) + " |\n")
    md.append("B_rs supervised values are final-epoch values (lower bounds), so B_rs differences involving them are "
              "approximate.\n")
    f1 = df.groupby(["condition", "config"]).f1.mean().unstack().reindex(ORDER)
    md += ["## Macro F1 (mean, %)\n", "| condition | " + " | ".join(NAMES[c] for c in CFGS) + " |",
           "|---|" + "---|" * len(CFGS)]
    md += [f"| {cond} | " + " | ".join(f"{f1.loc[cond, c]:.1f}" if c in f1 and pd.notna(f1.loc[cond, c]) else "–"
                                       for c in CFGS) + " |" for cond in ORDER if cond in f1.index]
    md.append("| paper | " + " | ".join(f"{PAPER_F1[c]:.2f}" if c in PAPER_F1 else "–" for c in CFGS) + " |\n")
    ts = test_share()
    if len(ts):
        ts.to_csv(OUT / "transductive_test_pseudolabels.csv", index=False)
        g = ts.groupby("run")[["test_accepted", "test_pseudo_precision", "pool_accepted"]].mean()
        md += ["## C runs: test images pseudo-labelled in Stage III (diagnostic only)\n",
               "| run | share of test images accepted | their precision vs hidden labels | share of whole pool accepted |",
               "|---|---|---|---|"]
        md += [f"| {r} | {x.test_accepted:.2f} | {x.test_pseudo_precision:.3f} | {x.pool_accepted:.2f} |" for r, x in g.iterrows()]
        md.append("")
    ck = checks()
    if len(ck):
        g = ck.groupby("check").same.agg(["sum", "count"])
        md += ["## Checks: the transductive pool changes only Stage III\n", "| check | identical / runs |", "|---|---|"]
        md += [f"| {c} | {int(x['sum'])}/{int(x['count'])} |" for c, x in g.iterrows()]
        md.append("")
    (OUT / "verdict.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
