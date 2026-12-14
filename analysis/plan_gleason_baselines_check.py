"""Pre-registered readings of D56 (the plan's §4 and §7 items still open on Gleason).

Same scoring and rule as D55 parts B-C (analysis/plan_paperlike_gleason_check.py): non-tie test patches of each fold's held-out slides,
15 pairs (folds 0-2 x seeds 0-4), paired by fold and seed. BA = balanced accuracy (primary). prec70 = pseudo-label
precision of the Stage II model on the top 70% of the unlabelled pool (hidden labels, diagnostics only; secondary).
Rule: PASS = mean >= +1.0, higher in >= 12/15 pairs and in >= 2/3 fold means. WORSE = mean <= -1.0 with <= 3/15 higher.
Missing runs show as 'incomplete'; the script can be run at any time.
Usage: python -I analysis/plan_gleason_baselines_check.py [--out results/plan_gleason_baselines_summary]
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from analysis.aggregate_runs import md_table  # noqa: E402
from plan_paperlike_gleason_check import G_PAIRS, READERS, judge_gleason, score_gleason  # noqa: E402

NAMES = {"hsrl_soft": ("soft", "HSRL, soft Stage II (Batch 3)"),
         "supported_linked": ("gleason_ext", "supported ordering, linked votes (D45/D55)"),
         "supported_counts": ("gleason_ext", "supported ordering, counts only (D45/D55)"),
         "supported_random_linked": ("gleason_plan", "control: same number of hinges, chosen at random"),
         "supported_conf_linked": ("gleason_plan", "control: same number of hinges, most extreme votes"),
         "agree_weighted": ("gleason_plan", "baseline: hinges weighted by vote agreement (plan §7)"),
         "inml": ("gleason_plan", "baseline: InML, Huai et al. 2018 (plan §7)"),
         "interval_linked": ("gleason_plan", "interval loss, linked votes (plan §3)"),
         "worstcase_counts": ("gleason_plan", "independent worst-case pair loss, counts only (plan §4)"),
         "joint_relax_counts": ("gleason_plan", "joint four-image loss, LP relaxation, counts only (plan §4)")}
# (question, [(a, b, judged)]); judged=False rows are reported, not part of a credit decision
QUESTIONS = [
    ("R1. Is supported ordering's gain the certificate, or just fewer hinges? Credited only if it beats both controls.",
     [("supported_linked", "supported_random_linked", True), ("supported_linked", "supported_conf_linked", True),
      ("supported_random_linked", "hsrl_soft", False), ("supported_conf_linked", "hsrl_soft", False)]),
    ("R2. The plan's §7 baselines. A vote-aware loss is credited 'beyond the baselines' only if it beats both.",
     [("agree_weighted", "hsrl_soft", True), ("inml", "hsrl_soft", True),
      ("supported_linked", "agree_weighted", True), ("supported_linked", "inml", True),
      ("supported_counts", "agree_weighted", False), ("supported_counts", "inml", False)]),
    ("R3. Interval loss (plan §3).",
     [("interval_linked", "hsrl_soft", True), ("interval_linked", "agree_weighted", True), ("interval_linked", "inml", True),
      ("interval_linked", "supported_linked", False)]),
    ("R4. Does joint compatibility matter (plan §4)? Credited only if joint beats the independent worst case.",
     [("joint_relax_counts", "worstcase_counts", True), ("worstcase_counts", "hsrl_soft", False),
      ("joint_relax_counts", "hsrl_soft", False)]),
]


def judge(t, m, a, b):
    r = judge_gleason(t, m, a, b)
    if r.get("mean") is not None and r["verdict"] == "no" and r["mean"] <= -1.0 and int(r["pairs"].split("/")[0]) <= 3:
        r["verdict"] = "WORSE"
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/plan_gleason_baselines_summary")
    out = ROOT / ap.parse_args().out
    out.mkdir(parents=True, exist_ok=True)
    lab = pd.read_csv(ROOT / "data/processed/gleason/p512/labels_benign-drop/patches.csv",
                      dtype={r: "Int64" for r in READERS}).set_index("patch_id")
    rows = []
    for c, (root, _) in NAMES.items():
        for f, s in G_PAIRS:
            d = ROOT / "results" / root / f"f{f}s{s}_{c}"
            if (d / "metrics.json").exists():
                rows.append({"cfg": c, "fold": f, "seed": s, **score_gleason(d, lab)})
    md = ["# D56: the plan's open Gleason items (pre-registered readings)\n",
          "Recorded before running in ASSUMPTIONS.md (D56). 15 pairs (3 folds × 5 seeds), final models, non-tie test "
          "patches. Rule: PASS = mean ≥ +1.0, higher in ≥ 12/15 pairs and in ≥ 2/3 fold means; WORSE = mean ≤ −1.0 with "
          "≤ 3/15 higher. BA is primary; precision at 70% coverage is secondary.\n"]
    if not rows:
        md.append("No runs yet.\n")
    else:
        R = pd.DataFrame(rows)
        R.round(5).to_csv(out / "gleason_plan_per_run.csv", index=False)
        t = {m: R.pivot_table(index=["fold", "seed"], columns="cfg", values=m) for m in ("bal", "acc", "soft_brier", "prec70")}
        get = lambda m, c: t[m][c].mean() if c in t[m] else None
        md += ["## Means over runs\n", md_table(pd.DataFrame([
            {"config": c, "what": w, "n": int(t["bal"][c].notna().sum()) if c in t["bal"] else 0, "bal acc": get("bal", c),
             "acc": get("acc", c), "soft Brier": get("soft_brier", c), "prec@70% cov": get("prec70", c)}
            for c, (_, w) in NAMES.items()]).round(3), floatfmt=3), ""]
        verdicts = []
        for q, pairs in QUESTIONS:
            res = [{**judge(t, m, a, b), "judged": "yes" if j else "reported"} for a, b, j in pairs for m in ("bal", "prec70")]
            md += [f"## {q}\n", md_table(pd.DataFrame(res)), ""]
            verdicts.append((q.split(".")[0], [r for r in res if r["judged"] == "yes" and r["metric"] == "BA"]))
        lines = []
        for key, rs in verdicts:
            if any(r["verdict"] == "incomplete" for r in rs):
                lines.append(f"{key}: incomplete")
            else:
                lines.append(f"{key}: " + "; ".join(f"{r['comparison']} {r['verdict']}" for r in rs))
        md += ["## Readings (BA, judged rows)\n", *[f"- {x}" for x in lines], ""]
    (out / "verdict.md").write_text("\n".join(md), encoding="utf-8")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print("\n".join(md))


if __name__ == "__main__":
    main()
