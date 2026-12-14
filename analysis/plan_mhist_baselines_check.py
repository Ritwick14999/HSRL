"""Pre-registered readings of D49 (Batch 16: next steps of the extension plan on MHIST).

Balanced accuracy (points) on the official MHIST test set, final model (after Stage III; supervised runs: end of
training), paired on the same draw. Rule (as D46): mean difference >= +1.0 point and positive in >= 8 of 10 draws
(>= 4 of 5 for the 5-draw relaxation check). A comparison with missing runs is reported as incomplete, never judged.
Pseudo-label precision at equal coverage is read from results/mhist_plan_pseudo_coverage/per_run.csv (hidden labels of
the unlabelled pool: evaluation only).

Usage: python -I analysis/plan_mhist_baselines_check.py [--out results/mhist_plan_summary]
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from analysis.aggregate_runs import md_table  # noqa: E402
from analysis.followup_check import judge  # noqa: E402

ROOTS = ["mhist", "mhist_ext", "mhist_d10", "mhist_plan", "mhist_sampling"]
D45 = ["supported", "interval", "worstcase", "joint"]
TAUS = {"0.70": "_tau70", "0.85": "", "0.95": "_tau95"}
CFGS = ["hsrl", "hsrl_no_t2", "hsrl_soft", "supervised_soft", *D45, "agree_weighted", "inml", "hsrl_soft_no_t2",
        "supported_t2reg", "drop_contradicted", "drop_random", "joint_relax",
        *[f"{c}{s}" for s in ("_tau70", "_tau95") for c in ("hsrl_soft", "supported")], "sampled", "sampled_interval"]
NAMES = {"sampled": "supported-order sampling + HSRL loss (D50)",
         "sampled_interval": "supported-order sampling + interval loss (D50)","agree_weighted": "agreement weighting", "inml": "InML (Huai et al. 2018)", "hsrl_soft_no_t2": "HSRL without term 2",
         "supported_t2reg": "supported, term 2 unfiltered", "drop_contradicted": "drop contradicted only",
         "drop_random": "drop the same number at random", "joint_relax": "joint, LP relaxation"}


def run_dir(cfg, k):
    hits = [ROOT / "results" / r / f"f{k}s{k}_{cfg}" for r in ROOTS]
    hits = [h for h in hits if (h / "metrics.json").exists()]
    assert len(hits) <= 1, f"run found twice: {hits}"
    return hits[0] if hits else None


def test_metric(d, key):
    m = json.load(open(d / "metrics.json"))
    ev = m["eval_stage3"] if "eval_stage3" in m else m["eval_supervised"]
    v = ev["test"]["overall"][key]
    return 100 * v


def table(key, draws=range(10)):
    rows = {}
    for c in CFGS:
        dirs = [run_dir(c, k) for k in draws]
        rows[c] = [test_metric(d, key) if d is not None else np.nan for d in dirs]
    return pd.DataFrame(rows, index=pd.Index(list(draws), name="draw"))


def compare(t, a, b, need, draws=range(10)):
    d = (t.loc[list(draws), a] - t.loc[list(draws), b]).dropna()
    if len(d) < len(list(draws)):
        return {"comparison": f"{a} − {b}", "mean": None, "up": f"incomplete ({len(d)}/{len(list(draws))})", "ci95": "",
                "pass": ""}
    return {"comparison": f"{a} − {b}", **judge(d, need)}


def hurts(t, a, b):
    d = (t[a] - t[b]).dropna()
    return len(d) == 10 and d.mean() <= -1.0 and (d > 0).sum() <= 2


def same_preds(d1, d2, name):
    f1, f2 = d1 / name, d2 / name
    if not (f1.exists() and f2.exists()):
        return None
    a, b = pd.read_csv(f1), pd.read_csv(f2)
    return bool(a.patch_id.equals(b.patch_id) and np.array_equal(a.filter(like="prob_").to_numpy(),
                                                                 b.filter(like="prob_").to_numpy()))


def stage1_sec(d):
    h = json.load(open(d / "metrics.json")).get("stage1", [])
    return float(np.mean([e["sec"] for e in h])) if h else np.nan


def last_epoch(d, key):
    h = json.load(open(d / "metrics.json")).get("stage1", [])
    return h[-1].get(key, np.nan) if h else np.nan


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/mhist_plan_summary")
    out = ROOT / ap.parse_args().out
    out.mkdir(parents=True, exist_ok=True)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    t = table("bal_acc")
    t.round(2).to_csv(out / "plan_per_draw.csv")
    md = ["# D49: next steps of the extension plan on MHIST (pre-registered readings)\n",
          "Balanced accuracy in points, paired by draw (10 draws, one shared test set). Pass = mean ≥ +1.0 and positive in "
          "≥ 8/10 draws (relaxation check: ≥ 4/5). CI = t-interval over draws. Recorded before running in ASSUMPTIONS.md "
          "(D49).\n"]

    means = []
    metrics = {k: table(k) for k in ("acc", "bal_acc", "macro_f1", "brier")}
    for c in CFGS:
        n = int(metrics["bal_acc"][c].notna().sum())
        means.append({"config": c, "what": NAMES.get(c, ""), "n": n,
                      **{k: (round(v[c].mean(), 2) if n else None) for k, v in metrics.items()}})
    md += ["## Means over draws (test, %)\n", md_table(pd.DataFrame(means), floatfmt=2), ""]

    def section(title, rows, reading):
        md.extend([f"## {title}\n", md_table(pd.DataFrame(rows), floatfmt=2), "", f"**Reading:** {reading}", ""])

    # R1 agreement weighting, R2 published baseline: the plan's losses are credited beyond a baseline only if they beat it
    for b, label in (("agree_weighted", "R1 agreement weighting (plan §7)"), ("inml", "R2 published baseline: InML")):
        rows = [compare(t, b, "hsrl_soft", 8)] + ([compare(t, "inml", "supervised_soft", 8)] if b == "inml" else [])
        rows += [compare(t, c, b, 8) for c in D45]
        beat = [r["comparison"].split(" − ")[0] for r in rows[-len(D45):] if r["pass"] == "PASS"]
        done = all(r["pass"] != "" for r in rows)
        section(label, rows, ("incomplete." if not done else
                              f"{b} vs hsrl_soft: {rows[0]['pass']}. Plan losses that beat {b} by the rule: "
                              + (", ".join(beat) if beat else "none") + "."))

    # R3 term 2
    rows = [compare(t, "hsrl_soft_no_t2", "hsrl_soft", 8), compare(t, "supported", "hsrl_soft_no_t2", 8),
            compare(t, "supported_t2reg", "supported", 8), compare(t, "supported", "hsrl_soft", 8),
            compare(t, "hsrl_no_t2", "hsrl", 8)]
    if all(r["pass"] != "" for r in rows[:3]):
        cert = rows[1]["pass"] == "PASS"
        reg = "helps" if rows[2]["pass"] == "PASS" else ("hurts" if hurts(t, "supported_t2reg", "supported") else
                                                        "has no measurable effect")
        reading = (f"dropping term 2 alone: {rows[0]['pass']}. Supported ordering's vote certificate "
                   + ("is credited beyond removing term 2." if cert else "is not credited beyond removing term 2 (removing "
                      "term-2 hinges does the work, or neither helps).")
                   + f" Term 2 kept as an unfiltered regulariser {reg} (vs supported).")
    else:
        reading = "incomplete."
    section("R3 term 2 (plan §5)", rows, reading)

    # R4 contradicted constraints: primary = pseudo-label precision at 70% coverage
    pc_path = ROOT / "results/mhist_plan_pseudo_coverage/per_run.csv"
    rows = []
    if pc_path.exists():
        pc = pd.read_csv(pc_path)
        pc = pc[pc.fold == pc.seed].pivot_table(index="fold", columns="cfg", values="prec@cov0.7") * 100
        pc = pc.reindex(range(10))
        for b in ("hsrl_soft", "drop_random"):
            r = compare(pc, "drop_contradicted", b, 8) if {"drop_contradicted", b} <= set(pc.columns) else \
                {"comparison": f"drop_contradicted − {b}", "mean": None, "up": "missing", "ci95": "", "pass": ""}
            rows.append({"metric": "precision at 70% coverage", **r})
    for b in ("hsrl_soft", "drop_random"):
        rows.append({"metric": "balanced accuracy", **compare(t, "drop_contradicted", b, 8)})
    prim = [r for r in rows if r["metric"].startswith("precision")]
    reading = ("incomplete." if len(prim) < 2 or any(r["pass"] == "" for r in prim) else
               "removing the contradicted constraints " + ("improves" if all(r["pass"] == "PASS" for r in prim) else
                                                           "does not improve")
               + " pseudo-label precision at matched coverage by the rule (vs both hsrl_soft and the random control).")
    kept = []
    for c in ("drop_contradicted", "drop_random"):
        ds = [run_dir(c, k) for k in range(10)]
        ds = [d for d in ds if d is not None]
        if ds:
            kept.append({"config": c, **{f"term {k} kept (last epoch)": round(np.nanmean([last_epoch(d, f"frac_kept{k}")
                                                                                         for d in ds]), 3) for k in (1, 2, 3)}})
    section("R4 contradicted constraints (plan §6)", rows, reading)
    if kept:
        md += ["Hinges kept per term (share of mined tuples, last Stage I epoch, mean over draws):\n",
               md_table(pd.DataFrame(kept)), ""]

    # R5 exact vs relaxed joint loss, draws 0-4
    r = compare(t, "joint_relax", "joint", 4, range(5))
    rows, ident2, ident3, ratio = [r], [], [], []
    for k in range(5):
        a, b = run_dir("joint_relax", k), run_dir("joint", k)
        if a is None or b is None:
            continue
        ident2.append(same_preds(a, b, "preds_stage2_test.csv"))
        ident3.append(same_preds(a, b, "preds_stage3_test.csv"))
        ratio.append(stage1_sec(a) / stage1_sec(b))
    extra = (f"Identical test predictions after Stage II: {sum(map(bool, ident2))}/{len(ident2)}, after Stage III: "
             f"{sum(map(bool, ident3))}/{len(ident3)}. Stage I time per epoch, relaxation / exact: "
             f"{np.mean(ratio):.2f} (mean over draws)." if ratio else "")
    d5 = (t.loc[range(5), "joint_relax"] - t.loc[range(5), "joint"]).dropna()
    moved = len(d5) == 5 and abs(d5.mean()) >= 1.0 and max((d5 > 0).sum(), (d5 < 0).sum()) >= 4
    section("R5 joint loss: exact counts vs LP relaxation (plan §7)", rows,
            ("incomplete. " if r["pass"] == "" else
             ("the relaxation changes the result (|mean| ≥ 1.0, same sign in ≥ 4/5). " if moved else
              "no measurable effect of the relaxation. ")) + extra)

    # R6 shared pseudo-label threshold study
    rows, signs = [], []
    pc = pd.read_csv(pc_path) if pc_path.exists() else None
    for tau, s in TAUS.items():
        a, b = f"supported{s}", f"hsrl_soft{s}"
        r = compare(t, a, b, 8)
        cov = {}
        if pc is not None:
            for c in (a, b):
                g = pc[(pc.cfg == c) & (pc.fold == pc.seed)]
                cov[c] = (f"{100 * g.tau_coverage.mean():.1f} / {100 * g.tau_precision.mean():.1f}"
                          if len(g) else None)
        rows.append({"tau": tau, "hsrl_soft": round(t[b].mean(), 2), "supported": round(t[a].mean(), 2), **r,
                     "coverage / precision, hsrl_soft": cov.get(b), "coverage / precision, supported": cov.get(a)})
        if r["mean"] is not None:
            signs.append(np.sign(r["mean"]))
    reading = ("incomplete." if len(signs) < 3 else
               ("the τ = 0.85 comparison is robust to τ (same sign at 0.70, 0.85 and 0.95)." if len(set(signs)) == 1 else
                "the τ = 0.85 comparison depends on τ (the sign changes).")
               + " No τ is selected from these results; the paper's 0.85 stays the reported setting.")
    section("R6 shared pseudo-label threshold study (plan §5)", rows, reading)

    # R7 (D50, amended): supported-order sampling, draws 0-9, only if Batch 17 ran (time rule)
    sd = [d for d in (run_dir(c, k) for c in ("sampled", "sampled_interval") for k in range(10)) if d is not None]
    if not sd:
        md += ["## R7 supported-order sampling (D50, plan §5)\n", "Not run (D50 time rule) or not finished.", ""]
    else:
        comps = [("sampled", "hsrl_soft"), ("sampled", "supported"), ("sampled_interval", "sampled"),
                 ("sampled_interval", "interval")]
        rows = [compare(t, a, b, 8) for a, b in comps]
        sp = ROOT / "results/mhist_sampling_pseudo_coverage/per_run.csv"
        if sp.exists():
            pc7 = pd.read_csv(sp)
            pc7 = pc7[pc7.fold == pc7.seed].pivot_table(index="fold", columns="cfg", values="prec@cov0.7").reindex(range(10)) * 100
            rows += [{**compare(pc7, a, b, 8), "comparison": f"{a} − {b} (precision at 70% coverage)"}
                     for a, b in comps if {a, b} <= set(pc7.columns)]
        share = {c: np.nanmean([last_epoch(d, "frac_cert_sampled") for d in sd if d.name.endswith("_" + c)])
                 for c in ("sampled", "sampled_interval")}
        verdicts = "; ".join(f"{r['comparison']}: {r['pass'] or 'incomplete'}" for r in rows[:4])
        section("R7 supported-order sampling (D50, plan §5)", rows,
                verdicts + ". Anchors with a sampled tuple (last Stage I epoch): "
                + ", ".join(f"{c} {v:.2f}" for c, v in share.items() if not np.isnan(v)) + ".")

    # checks: tau runs reuse Stage I, so Stage II must be identical to the tau = 0.85 run of the same draw
    chk = []
    for c in ("hsrl_soft", "supported"):
        for s in ("_tau70", "_tau95"):
            res = [same_preds(run_dir(f"{c}{s}", k), run_dir(c, k), "preds_stage2_test.csv")
                   for k in range(10) if run_dir(f"{c}{s}", k) is not None and run_dir(c, k) is not None]
            chk.append({"check": f"Stage II test predictions {c}{s} = {c} (τ 0.85)", "identical / runs":
                        f"{sum(map(bool, res))}/{len(res)}"})
    inml = [d for d in (run_dir("inml", k) for k in range(10)) if d is not None]
    if inml:
        chk += [{"check": f"InML triplets enforced, {n} (last epoch, mean)", "identical / runs":
                 round(np.nanmean([last_epoch(d, f"frac_enf_{n}") for d in inml]), 3)} for n in ("apn", "apc", "anc")]
    md += ["## Checks\n", md_table(pd.DataFrame(chk)), ""]
    (out / "verdict.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
