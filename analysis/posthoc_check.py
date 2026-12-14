"""D58 ADDITIONAL ANALYSIS (no training; not part of the professor's plan): what the models we already trained give
without any new training, and where they fail. Pre-registered in ASSUMPTIONS.md (D58) before it runs.

Two steps:
  --infer   GPU, about 45-75 min. For each saved model (model_final.pt) listed in RUNS: predictions on the validation
            and test images under 8 views (4 rotations x horizontal flip), averaged ("test-time augmentation", TTA).
            Writes results/posthoc/<root>/<run>/preds_tta_{val,test}.csv and checks that the plain view reproduces the
            saved predictions. Never writes into the original run folders. Resumable: finished runs are skipped.
            Refuses to start while another job holds results/.queue.lock; holds the lock itself while it runs.
  (default) CPU, about 1 min. Readings, from the saved and the TTA predictions:
            P1  TTA - plain, FixMatch+ (official split, 10 draws), balanced accuracy. "Plain" here is the first view of
                the same inference pass, so hardware and bf16 rounding are the same on both sides.
            P2  decision threshold chosen on VALIDATION (max validation balanced accuracy) - plain threshold 0.5,
                FixMatch+.
            P3  TTA + validation threshold - plain (saved predictions), FixMatch+.
            P4  ensemble (mean probability of FixMatch+, FixMatch and HSRL soft trained on the same labelled draw)
                - FixMatch+.
            P5  paper-like protocol (5 draws): FixMatch+ with TTA - plain, accuracy and balanced accuracy; accuracy
                against the paper's 86.18% (descriptive only).
            A gain counts as PASS when the mean is >= +1.0 and higher in >= 8/10 draws (>= 4/5 on the paper-like
            protocol), the rule used everywhere else in this project. Every other method is reported, not judged.
            D1  (descriptive) accuracy and mean confidence by how the 7 pathologists split on each test image
                (7-0, 6-1, 5-2, 4-3).
            D2  (descriptive) temperature fitted on validation labels: soft Brier against the test vote share before
                and after.
LEAKAGE RULE: thresholds and temperatures are chosen on validation majority labels only (the held-out validation
split already used for model selection, D57). Test labels and votes are read only to score. No vote of an unlabelled
image is read.
Usage: python -I analysis/posthoc_check.py --infer      (needs the GPU; not while a queue runs)
       python -I analysis/posthoc_check.py              (readings -> results/posthoc_summary/)
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from analysis.aggregate_runs import md_table  # noqa: E402

OUT_RUNS = ROOT / "results" / "posthoc"
OUT = ROOT / "results" / "posthoc_summary"
LOCK = ROOT / "results" / ".queue.lock"
PAPER_ACC = 86.18
OFFICIAL, PAPERLIKE = list(range(10)), list(range(5))

# method -> (candidate (results root, run-name pattern) pairs, prediction tag). Official split unless *_rs.
RUNS = {
    "fixmatch_plus": ([("fixmatch_plus", "f{k}s{k}_fm_ema_cos_da_long")], "fixmatch"),
    "fixmatch": ([("mhist_fixmatch", "f{k}s{k}_fixmatch")], "fixmatch"),
    "hsrl_soft": ([("mhist", "f{k}s{k}_hsrl_soft"), ("mhist_d10", "f{k}s{k}_hsrl_soft")], "stage3"),
    "hsrl": ([("mhist", "f{k}s{k}_hsrl"), ("mhist_d10", "f{k}s{k}_hsrl")], "stage3"),
    "supervised_soft": ([("mhist", "f{k}s{k}_supervised_soft"), ("mhist_d10", "f{k}s{k}_supervised_soft")],
                        "supervised"),
    "interval": ([("mhist_ext", "f{k}s{k}_interval"), ("mhist_d10", "f{k}s{k}_interval")], "stage3"),
    "fixmatch_plus_rs": ([("fixmatch_plus", "f{k}s{k}_fm_ema_cos_da_long_rs")], "fixmatch"),
    "fixmatch_rs": ([("mhist_paperlike", "f{k}s{k}_fixmatch_rs")], "fixmatch"),
    "hsrl_rs": ([("mhist_paperproto", "f{k}s{k}_hsrl_rs")], "stage3"),
}
ENSEMBLE = ["fixmatch_plus", "fixmatch", "hsrl_soft"]
LABEL_SETS = {False: "data/processed/mhist/labels_p10/patches.csv", True: "data/processed/mhist/labels_p10allrs/patches.csv"}


def draws_of(method):
    return PAPERLIKE if method.endswith("_rs") else OFFICIAL


def run_dir(method, k):
    """(results root, run folder) of `method` on draw k, or None if missing."""
    for root, pat in RUNS[method][0]:
        d = ROOT / "results" / root / pat.format(k=k)
        if (d / "model_final.pt").exists() and (d / "config.yaml").exists():
            return root, d
    return None


def tta_dir(method, k):
    hit = run_dir(method, k)
    return None if hit is None else OUT_RUNS / hit[0] / hit[1].name


# ------------------------------------------------------------------------------------------------ inference (GPU)
def dihedral_views(x):
    """The 8 views of a batch [B, C, H, W]: rotations by 0/90/180/270 degrees, each with and without a horizontal
    flip. The first view is the image itself."""
    import torch
    out = []
    for k in range(4):
        r = torch.rot90(x, k, (2, 3))
        out += [r, r.flip(3)]
    return out


def _lock_free():
    if not LOCK.exists():
        return True
    try:
        pid = int(LOCK.read_text().split()[0])
        import psutil
        return not psutil.pid_exists(pid)
    except Exception:
        return False


def infer(batch_size=128, num_workers=2):
    import torch
    import torch.nn.functional as F
    from torch.utils.data import DataLoader

    from hsrl.data import load_dataset
    from hsrl.data.base import ImageDataset, build_transforms
    from hsrl.models import HSRLNet
    from hsrl.utils import load_config

    if not _lock_free():
        sys.exit(f"{LOCK} is held by another job: pause it first (results/STOP) or wait.")
    LOCK.write_text(f"{os.getpid()} posthoc_check --infer {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
    try:
        dev = torch.device("cuda")
        checks, data_cache, t0 = [], {}, time.time()
        jobs = [(m, k) for m in RUNS for k in draws_of(m) if run_dir(m, k)]
        print(f"{len(jobs)} saved models", flush=True)
        for i, (m, k) in enumerate(jobs, 1):
            root, d = run_dir(m, k)
            od = tta_dir(m, k)
            if (od / "preds_tta_test.csv").exists() and (od / "preds_tta_val.csv").exists():
                continue
            cfg = load_config(d / "config.yaml")
            key = json.dumps(cfg["data"], sort_keys=True, default=str)
            if key not in data_cache:
                data_cache.clear()
                data_cache[key] = load_dataset(cfg["data"])
            data = data_cache[key]
            model = HSRLNet(n_classes=data.n_classes, **{**cfg["model"], "pretrained": False}).to(dev)
            model.load_state_dict(torch.load(d / "model_final.pt", map_location=dev))
            model.eval()
            amp = {"bf16": torch.bfloat16, "fp16": torch.float16, "none": None}[cfg.get("amp", "bf16")]
            od.mkdir(parents=True, exist_ok=True)
            for split in ("val", "test"):
                df = getattr(data, split)
                dl = DataLoader(ImageDataset(df, data.image_root, build_transforms(cfg["augment"], False)),
                                batch_size=batch_size, shuffle=False, num_workers=num_workers)
                plain, tta = [], []
                with torch.no_grad():
                    for b in dl:
                        x = b["image"].to(dev, non_blocking=True)
                        ps = []
                        for v in dihedral_views(x):
                            with torch.autocast("cuda", dtype=amp or torch.float32, enabled=amp is not None):
                                logits = model.classify(model.features(v))
                            ps.append(F.softmax(logits.float(), 1).cpu())
                        plain.append(ps[0])
                        tta.append(torch.stack(ps).mean(0))
                plain, tta = torch.cat(plain).numpy(), torch.cat(tta).numpy()
                cols = lambda p: {f"prob_{c}": p[:, c] for c in range(p.shape[1])}  # noqa: E731
                pd.DataFrame({"patch_id": df.patch_id.to_numpy(), **cols(plain)}).to_csv(
                    od / f"preds_plain_{split}.csv", index=False)       # same pass, first view only
                pd.DataFrame({"patch_id": df.patch_id.to_numpy(), **cols(tta)}).to_csv(od / f"preds_tta_{split}.csv",
                                                                                     index=False)
                saved = pd.read_csv(d / f"preds_{RUNS[m][1]}_{split}.csv").set_index("patch_id")
                diff = np.abs(saved.loc[df.patch_id, "prob_1"].to_numpy() - plain[:, 1]).max()
                checks.append({"method": m, "draw": k, "split": split, "run": f"{root}/{d.name}",
                               "max_abs_diff_plain_vs_saved": float(diff)})
            del model
            torch.cuda.empty_cache()
            print(f"[{i}/{len(jobs)}] {m} draw {k}  ({time.time() - t0:.0f}s)", flush=True)
        if checks:
            OUT.mkdir(parents=True, exist_ok=True)
            f = OUT / "tta_identity_check.csv"
            old = pd.read_csv(f) if f.exists() else pd.DataFrame()
            pd.concat([old, pd.DataFrame(checks)]).to_csv(f, index=False)
            print(f"plain view vs saved predictions: max |diff| {max(c['max_abs_diff_plain_vs_saved'] for c in checks):.4g}")
    finally:
        LOCK.unlink(missing_ok=True)


# ------------------------------------------------------------------------------------------------ readings (CPU)
def margin_label(votes, n):
    """'7-0', '6-1', '5-2' or '4-3': how the n pathologists split on an image."""
    hi = np.maximum(votes, n - votes)
    return [f"{h}-{t}" for h, t in zip(hi, n - hi)]


def scores(p1, y, q, thr=0.5):
    pred = (p1 > thr).astype(int)
    return {"bal": 100 * np.mean([(pred[y == c] == c).mean() for c in (0, 1)]), "acc": 100 * (pred == y).mean(),
            "soft_brier": float(np.mean((p1 - q) ** 2)), "ssa_rate": 100 * pred.mean()}


def val_threshold(p1_val, y_val):
    """Threshold with the highest VALIDATION balanced accuracy (grid 0.05-0.95; ties -> closest to 0.5)."""
    grid = np.round(np.arange(0.05, 0.951, 0.01), 2)
    bal = np.array([scores(p1_val, y_val, y_val.astype(float), t)["bal"] for t in grid])
    best = np.flatnonzero(bal >= bal.max() - 1e-9)
    return float(grid[best[np.argmin(np.abs(grid[best] - 0.5))]])


def val_temperature(p1_val, y_val):
    """Temperature T minimising validation log loss of sigmoid(logit / T) against validation majority labels."""
    z = np.log(np.clip(p1_val, 1e-6, 1 - 1e-6) / np.clip(1 - p1_val, 1e-6, 1))
    grid = np.exp(np.linspace(np.log(0.25), np.log(8.0), 141))
    nll = [-np.mean(y_val * np.log(s) + (1 - y_val) * np.log(1 - s))
           for s in (np.clip(1 / (1 + np.exp(-z / T)), 1e-6, 1 - 1e-6) for T in grid)]
    return float(grid[int(np.argmin(nll))])


def apply_temperature(p1, T):
    z = np.log(np.clip(p1, 1e-6, 1 - 1e-6) / np.clip(1 - p1, 1e-6, 1))
    return 1 / (1 + np.exp(-z / T))


def load_preds(method, k, split, tta=False):
    """tta=False: the run's saved predictions; tta=True: the 8-view average; tta="plain": the first view of the same
    inference pass (the fair baseline for TTA: same hardware and precision, only the views differ)."""
    hit = run_dir(method, k)
    if hit is None:
        return None
    if tta:
        f = tta_dir(method, k) / f"preds_{'plain' if tta == 'plain' else 'tta'}_{split}.csv"
    else:
        f = hit[1] / f"preds_{RUNS[method][1]}_{split}.csv"
    return pd.read_csv(f).set_index("patch_id").prob_1 if f.exists() else None


def per_draw(labs):
    rows, margins = [], []
    for m in RUNS:
        lab = labs[m.endswith("_rs")]
        for k in draws_of(m):
            pv, pt = load_preds(m, k, "val"), load_preds(m, k, "test")
            if pv is None or pt is None:
                continue
            yv = lab.loc[pv.index].majority_label.to_numpy().astype(int)
            L = lab.loc[pt.index]
            y, q = L.majority_label.to_numpy().astype(int), (L.votes_g4 / L.n_readers).to_numpy()
            thr, T = val_threshold(pv.to_numpy(), yv), val_temperature(pv.to_numpy(), yv)
            row = {"method": m, "draw": k, "thr": thr, "T": T}
            row.update({f"plain_{a}": b for a, b in scores(pt.to_numpy(), y, q).items()})
            row.update({f"thr_{a}": b for a, b in scores(pt.to_numpy(), y, q, thr).items()})
            row["temp_soft_brier"] = float(np.mean((apply_temperature(pt.to_numpy(), T) - q) ** 2))
            tv, tt = load_preds(m, k, "val", True), load_preds(m, k, "test", True)
            pp = load_preds(m, k, "test", "plain")
            if pp is not None:
                row.update({f"pass_{a}": b for a, b in scores(pp.loc[pt.index].to_numpy(), y, q).items()})
            if tv is not None and tt is not None:
                tthr = val_threshold(tv.to_numpy(), yv)
                row["tta_thr"] = tthr
                row.update({f"tta_{a}": b for a, b in scores(tt.loc[pt.index].to_numpy(), y, q).items()})
                row.update({f"ttathr_{a}": b for a, b in scores(tt.loc[pt.index].to_numpy(), y, q, tthr).items()})
            rows.append(row)
            if not m.endswith("_rs"):
                p, n = pt.to_numpy(), L.n_readers.to_numpy()
                pred = (p > 0.5).astype(int)
                margins.append(pd.DataFrame({"method": m, "draw": k, "margin": margin_label(L.votes_g4.to_numpy(), n),
                                             "correct": (pred == y).astype(float),
                                             "confidence": np.maximum(p, 1 - p)}))
    ens = []
    for k in OFFICIAL:
        ps = [load_preds(m, k, "test") for m in ENSEMBLE]
        vs = [load_preds(m, k, "val") for m in ENSEMBLE]
        if any(p is None for p in ps + vs):
            continue
        idx = ps[0].index
        L = labs[False].loc[idx]
        y, q = L.majority_label.to_numpy().astype(int), (L.votes_g4 / L.n_readers).to_numpy()
        ens.append({"method": "ensemble", "draw": k,
                    **{f"plain_{a}": b for a, b in scores(np.mean([p.loc[idx].to_numpy() for p in ps], 0), y, q).items()}})
    R = pd.DataFrame(rows + ens)
    M = pd.concat(margins) if margins else pd.DataFrame(columns=["method", "draw", "margin", "correct", "confidence"])
    return R, M


def judge(R, a_method, a_col, b_method, b_col, draws, need, name):
    A = R[R.method == a_method].set_index("draw").reindex(draws)
    B = R[R.method == b_method].set_index("draw").reindex(draws)
    row = {"reading": name, "draws": f"{draws[0]}–{draws[-1]}"}
    if a_col not in A or b_col not in B or A[a_col].isna().any() or B[b_col].isna().any():
        return {**row, "mean": None, "verdict": "incomplete"}
    d = A[a_col] - B[b_col]
    up, n = int((d > 0).sum()), len(d)
    h = stats.t.ppf(0.975, n - 1) * d.std(ddof=1) / np.sqrt(n)
    return {**row, "mean": round(d.mean(), 2), "higher": f"{up}/{n}", "ci95": f"[{d.mean() - h:+.2f}, {d.mean() + h:+.2f}]",
            "verdict": "PASS" if d.mean() >= 1.0 and up >= need else "no"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--infer", action="store_true")
    args = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if args.infer:
        infer()
        return
    labs = {rs: pd.read_csv(ROOT / f).set_index("patch_id") for rs, f in LABEL_SETS.items()}
    R, M = per_draw(labs)
    OUT.mkdir(parents=True, exist_ok=True)
    R.round(4).to_csv(OUT / "per_draw.csv", index=False)
    cols = [c for c in ["plain_bal", "pass_bal", "tta_bal", "thr_bal", "ttathr_bal", "plain_acc", "tta_acc", "plain_soft_brier",
                        "temp_soft_brier", "plain_ssa_rate", "thr_ssa_rate", "thr", "T"] if c in R]
    S = R.groupby("method", sort=False)[cols].mean().round(3).reset_index()
    md = ["# D58 additional analysis (no training; not part of the professor's plan): pre-registered readings\n",
          "Recorded before running in ASSUMPTIONS.md (D58). Thresholds and temperatures chosen on validation only; test "
          "labels and votes used only to score. Runs without TTA predictions show as 'incomplete'.\n",
          "## Mean over draws (official split: 10 draws; *_rs: paper-like protocol, 5 draws)\n",
          "plain = saved predictions, threshold 0.5; pass = first view of the TTA pass (the baseline for TTA); "
          "tta = 8-view average; thr = validation-chosen threshold; "
          "ttathr = both; temp = validation-fitted temperature.\n", md_table(S, floatfmt=3), "",
          "## Pre-registered readings (PASS = mean ≥ +1.0 and ≥ 8/10, or ≥ 4/5 on the paper-like protocol)\n",
          md_table(pd.DataFrame([
              judge(R, "fixmatch_plus", "tta_bal", "fixmatch_plus", "pass_bal", OFFICIAL, 8, "P1 TTA − plain, BA"),
              judge(R, "fixmatch_plus", "thr_bal", "fixmatch_plus", "plain_bal", OFFICIAL, 8, "P2 val threshold − plain, BA"),
              judge(R, "fixmatch_plus", "ttathr_bal", "fixmatch_plus", "plain_bal", OFFICIAL, 8, "P3 TTA + threshold − plain, BA"),
              judge(R, "ensemble", "plain_bal", "fixmatch_plus", "plain_bal", OFFICIAL, 8, "P4 ensemble − FixMatch+, BA"),
              judge(R, "fixmatch_plus_rs", "tta_acc", "fixmatch_plus_rs", "pass_acc", PAPERLIKE, 4,
                    "P5 paper-like TTA − plain, accuracy"),
              judge(R, "fixmatch_plus_rs", "tta_bal", "fixmatch_plus_rs", "pass_bal", PAPERLIKE, 4,
                    "P5 paper-like TTA − plain, BA")])), ""]
    rs = R[R.method == "fixmatch_plus_rs"]
    if "tta_acc" in rs and rs.tta_acc.notna().all() and len(rs):
        md.append(f"Paper-like FixMatch+ with TTA: mean accuracy {rs.tta_acc.mean():.2f}% (draws "
                  f"{rs.tta_acc.min():.2f}–{rs.tta_acc.max():.2f}; {int((rs.tta_acc > PAPER_ACC).sum())}/{len(rs)} above "
                  f"{PAPER_ACC}); the paper's test set is not ours, so this is descriptive.\n")
    if len(M):
        T = M.groupby(["method", "margin"]).agg(accuracy=("correct", "mean"), confidence=("confidence", "mean"),
                                                images=("correct", "size")).reset_index()
        T["accuracy"], T["confidence"] = 100 * T.accuracy, 100 * T.confidence
        T["images"] = (T.images / M.groupby(["method", "margin"]).draw.nunique().to_numpy()).round().astype(int)
        T.round(2).to_csv(OUT / "margin.csv", index=False)
        W = T.pivot(index="method", columns="margin", values=["accuracy", "confidence"]).round(1)
        W.columns = [f"{a} {b}" for a, b in W.columns]
        md += ["## D1: test images by how the 7 pathologists split (official split, mean over draws)\n",
               "Accuracy against the majority, and the model's mean confidence in its own answer. A 4–3 image is one "
               "the pathologists themselves split on (4/7 = 57% agreement).\n",
               md_table(W.reset_index(), floatfmt=1), ""]
    (OUT / "verdict.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
