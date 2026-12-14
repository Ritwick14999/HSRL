"""D62 ADDITIONAL ANALYSIS (no training; not part of the professor's plan): a Peterson-style robustness test of the saved
MHIST models. Pre-registered in ASSUMPTIONS.md (D62) before it runs. Peterson et al. (ICCV 2019) found that training on
the full human vote distribution makes models more robust under distribution shift; we never tested that claim here.

The shifts are SYNTHETIC changes of the test images (stain, colour, blur). They are not the same as images from a new
hospital or scanner (the professor's plan says so too), and every write-up must present them that way.

Steps:
  --examples  CPU, seconds. Writes a few corrupted TRAINING images to results/robustness/examples/ to check by eye that
              the three severities look mild / moderate / strong. Loads no model.
  --infer     GPU, about 30-40 min. Builds the corrupted test sets once (results/robustness/cache/, uint8, the same
              images for every model), then for each saved model in RUNS predicts on every condition and writes
              results/robustness/<root>/<run>/preds_<condition>.csv. Checks that the clean condition reproduces the
              saved predictions. Never writes into the run folders. Resumable: finished models are skipped. Refuses
              to start while another job holds results/.queue.lock; holds the lock itself while it runs.
  (default)   CPU, about 1 min. Pre-registered readings -> results/robustness_summary/verdict.md.

Conditions (fixed in D62 before any model was run; per-image random parameters from a fixed seed, identical for every
model): clean; stain_1..3 (HED stain change); colour_1..3 (brightness, contrast, saturation, hue); blur_1..3 (Gaussian).

Readings, paired over the 10 official-split draws (same labelled draw for both sides of each pair):
  Primary pair  vm_soft - fixmatch_plus (same FixMatch+ recipe; only the labelled targets differ: vote shares vs
                majority labels).
    R1 robustness:  drop = clean BA - mean BA over the 9 shifted conditions; difference of drops <= -1.0 and a smaller
                    drop in >= 8/10 draws.
    R2 shifted BA:  mean BA over the 9 shifted conditions, difference >= +1.0 and higher in >= 8/10 draws.
    R3 shifted NLL: mean cross-entropy against the majority label over the 9 shifted conditions (Peterson's measure),
                    lower in >= 8/10 draws.
  Secondary pairs, same three rules: supervised_soft - supervised, hsrl_soft - hsrl (soft vs hard targets inside the
  same method). Peterson's claim is supported here only if the primary pair passes R1 or R3 AND at least one
  secondary pair moves the same way (mean of the same sign).
  Descriptive: every method and condition (BA, accuracy, NLL, soft Brier against the clean vote share, mean
  confidence); vm_full and fixmatch; exact sign-test p for every paired reading.
LEAKAGE RULE: nothing is trained or chosen; test labels and votes are read only to score.
Usage: python -I analysis/robustness_check.py --examples
       python -I analysis/robustness_check.py --infer      (needs the GPU; not while a queue runs)
       python -I analysis/robustness_check.py              (readings)
"""
import argparse
import json
import os
import sys
import time
import zlib
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from analysis.aggregate_runs import md_table  # noqa: E402
from analysis.posthoc_stats import paired, sign_p  # noqa: E402

OUT_RUNS = ROOT / "results" / "robustness"
CACHE = OUT_RUNS / "cache"
OUT = ROOT / "results" / "robustness_summary"
LOCK = ROOT / "results" / ".queue.lock"
LABELS = ROOT / "data" / "processed" / "mhist" / "labels_p10" / "patches.csv"
IMAGE_ROOT = ROOT / "data" / "mhist"
DRAWS = list(range(10))
IMAGENET_MEAN, IMAGENET_STD = (0.485, 0.456, 0.406), (0.229, 0.224, 0.225)

# method -> (candidate (results root, run-name pattern) pairs, prediction tag). Official split, final saved models.
RUNS = {
    "vm_soft": ([("votematch", "f{k}s{k}_vm_soft")], "fixmatch"),
    "vm_full": ([("votematch", "f{k}s{k}_vm_full")], "fixmatch"),
    "fixmatch_plus": ([("fixmatch_plus", "f{k}s{k}_fm_ema_cos_da_long")], "fixmatch"),
    "fixmatch": ([("mhist_fixmatch", "f{k}s{k}_fixmatch")], "fixmatch"),
    "supervised_soft": ([("mhist", "f{k}s{k}_supervised_soft"), ("mhist_d10", "f{k}s{k}_supervised_soft")], "supervised"),
    "supervised": ([("mhist", "f{k}s{k}_supervised"), ("mhist_d10", "f{k}s{k}_supervised")], "supervised"),
    "hsrl_soft": ([("mhist", "f{k}s{k}_hsrl_soft"), ("mhist_d10", "f{k}s{k}_hsrl_soft")], "stage3"),
    "hsrl": ([("mhist", "f{k}s{k}_hsrl"), ("mhist_d10", "f{k}s{k}_hsrl")], "stage3"),
}
PAIRS = [("vm_soft", "fixmatch_plus", "primary"), ("supervised_soft", "supervised", "secondary"),
         ("hsrl_soft", "hsrl", "secondary")]
NAMES = {"vm_soft": "VoteMatch, soft votes", "vm_full": "VoteMatch, + unsure-image term", "fixmatch_plus": "FixMatch+",
         "fixmatch": "FixMatch", "supervised_soft": "Supervised, soft targets", "supervised": "Supervised, hard targets",
         "hsrl_soft": "HSRL, soft Stage II", "hsrl": "HSRL"}

# Severity levels, fixed before any model is run (D62). Training used colour jitter up to brightness / contrast /
# saturation 0.2 and hue 0.05 (configs/hsrl_gleason.yaml, inherited by every MHIST config), so colour_1 sits at the edge
# of what the models saw in training and colour_2-3 go beyond it. Stain: per image and per stain channel (haematoxylin,
# eosin, residual) of the HED colour deconvolution (Ruifrok & Johnston 2001, as in scikit-image), concentration
# c -> alpha * c + beta * mean(c), alpha = 1 + s u1, beta = s u2, u ~ U(-1, 1). Colour: factors 1 + b u, hue shift h u,
# in a random order. The draws u are per image and family and shared by the three levels (nested severities). Blur:
# Gaussian, sigma in pixels at 224 px.
SEVERITY = {
    "stain": [0.10, 0.25, 0.50],                                   # s
    "colour": [(0.20, 0.05), (0.35, 0.10), (0.50, 0.15)],          # (brightness/contrast/saturation b, hue h)
    "blur": [0.5, 1.0, 2.0],                                       # sigma
}
CONDITIONS = ["clean"] + [f"{f}_{i}" for f in ("stain", "colour", "blur") for i in (1, 2, 3)]
SHIFTED = CONDITIONS[1:]
SEED = 20261212

# HED colour deconvolution matrix (Ruifrok & Johnston 2001; the matrix scikit-image uses).
RGB_FROM_HED = np.array([[0.65, 0.70, 0.29], [0.07, 0.99, 0.11], [0.27, 0.57, 0.78]])
HED_FROM_RGB = np.linalg.inv(RGB_FROM_HED)
_LOG_ADJUST = np.log(1e-6)


# ------------------------------------------------------------------------------------------------ corruptions (CPU)
def rgb2hed(rgb):
    """uint8 or [0, 1] float RGB [H, W, 3] -> stain concentrations [H, W, 3]: scikit-image's separate_stains without its
    clipping at 0, so that hed2rgb(rgb2hed(x)) == x and only the deliberate change alters an image."""
    x = rgb.astype(np.float64) / 255.0 if rgb.dtype == np.uint8 else rgb.astype(np.float64)
    x = np.maximum(x, 1e-6)
    return (np.log(x) / _LOG_ADJUST) @ HED_FROM_RGB


def hed2rgb(hed):
    """Stain concentrations -> uint8 RGB (scikit-image's combine_stains, then rounded)."""
    rgb = np.exp(-(hed * -_LOG_ADJUST) @ RGB_FROM_HED)
    return np.clip(np.round(np.clip(rgb, 0, 1) * 255), 0, 255).astype(np.uint8)


def image_rng(family, patch_id):
    """The same random draws for an image and corruption family in every model and every rerun. The three levels of a
    family share these draws and only scale them, so a higher level is the same change, larger."""
    return np.random.default_rng([SEED, zlib.crc32(family.encode()), zlib.crc32(str(patch_id).encode())])


def corrupt(img, condition, patch_id):
    """img: uint8 RGB [H, W, 3]. Returns the corrupted uint8 image of the same size."""
    if condition == "clean":
        return img.copy()
    family, level = condition.rsplit("_", 1)
    sev, rng = SEVERITY[family][int(level) - 1], image_rng(family, patch_id)
    if family == "stain":
        hed = rgb2hed(img)
        u = rng.uniform(-1, 1, (2, 3))                          # shared by the three levels
        alpha, beta = 1 + sev * u[0], sev * u[1]
        mean = hed.reshape(-1, 3).mean(0)
        return hed2rgb(hed * alpha + beta * mean)
    import torch
    from torchvision.transforms.v2 import functional as TF
    t = torch.from_numpy(np.ascontiguousarray(img)).permute(2, 0, 1)
    if family == "colour":
        b, h = sev
        u, order = rng.uniform(-1, 1, 4), rng.permutation(4)    # shared by the three levels
        fb, fc, fs, fh = 1 + b * u[0], 1 + b * u[1], 1 + b * u[2], h * u[3]
        ops = [lambda x: TF.adjust_brightness(x, fb), lambda x: TF.adjust_contrast(x, fc),
               lambda x: TF.adjust_saturation(x, fs), lambda x: TF.adjust_hue(x, fh)]
        for i in order:
            t = ops[i](t)
    elif family == "blur":
        k = 2 * int(np.ceil(3 * sev)) + 1
        t = TF.gaussian_blur(t, [k, k], [sev, sev])
    else:
        raise ValueError(condition)
    return t.permute(1, 2, 0).numpy().astype(np.uint8)


def load_rgb(path):
    from PIL import Image
    with Image.open(path) as im:
        return np.asarray(im.convert("RGB"))


def to_input(batch_uint8):
    """uint8 [B, H, W, 3] -> normalised float tensor [B, 3, H, W], exactly as build_transforms(aug, train=False) does for
    MHIST (no resize: the tiles are 224 x 224)."""
    import torch
    x = torch.as_tensor(batch_uint8).permute(0, 3, 1, 2).float() / 255.0
    m = torch.tensor(IMAGENET_MEAN).view(1, 3, 1, 1)
    s = torch.tensor(IMAGENET_STD).view(1, 3, 1, 1)
    return (x - m) / s


def build_cache(test):
    """One uint8 array per condition, rows in the order of `test`; built once and shared by every model."""
    CACHE.mkdir(parents=True, exist_ok=True)
    ids = test.patch_id.to_numpy()
    (CACHE / "patch_ids.json").write_text(json.dumps(ids.tolist()))
    clean = None
    for c in CONDITIONS:
        f = CACHE / f"{c}.npy"
        if f.exists():
            continue
        if clean is None:
            clean = np.stack([load_rgb(IMAGE_ROOT / p) for p in test.path])
        np.save(f, np.stack([corrupt(img, c, pid) for img, pid in zip(clean, ids)]))
        print(f"cache {c} written", flush=True)


def examples(n=3):
    """A few corrupted TRAINING images (never test) for a visual check of the severities. No model is loaded."""
    from PIL import Image
    lab = pd.read_csv(LABELS)
    tr = lab[lab.partition == "train"].sample(n, random_state=0)
    out = OUT_RUNS / "examples"
    out.mkdir(parents=True, exist_ok=True)
    for _, r in tr.iterrows():
        img = load_rgb(IMAGE_ROOT / r.path)
        tiles = [corrupt(img, c, r.patch_id) for c in CONDITIONS]
        grid = np.concatenate([np.concatenate(tiles[:1] + tiles[1:4], 1), np.concatenate(tiles[:1] + tiles[4:7], 1),
                               np.concatenate(tiles[:1] + tiles[7:10], 1)], 0)
        Image.fromarray(grid).save(out / f"{r.patch_id}.png")
    print(f"rows: stain / colour / blur; columns: clean, level 1, 2, 3 -> {out}")


# ------------------------------------------------------------------------------------------------ inference (GPU)
def run_dir(method, k):
    for root, pat in RUNS[method][0]:
        d = ROOT / "results" / root / pat.format(k=k)
        if (d / "model_final.pt").exists() and (d / "config.yaml").exists():
            return root, d
    return None


def out_dir(method, k):
    hit = run_dir(method, k)
    return None if hit is None else OUT_RUNS / hit[0] / hit[1].name


def _lock_free():
    if not LOCK.exists():
        return True
    try:
        pid = int(LOCK.read_text().split()[0])
        import psutil
        return not psutil.pid_exists(pid)
    except Exception:
        return False


def infer(batch_size=128):
    import torch
    import torch.nn.functional as F

    from hsrl.models import HSRLNet
    from hsrl.utils import load_config

    if not _lock_free():
        sys.exit(f"{LOCK} is held by another job: pause it first (results/STOP) or wait.")
    LOCK.write_text(f"{os.getpid()} robustness_check --infer {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
    try:
        lab = pd.read_csv(LABELS)
        test = lab[lab.partition == "test"].reset_index(drop=True)
        build_cache(test)
        ids = json.loads((CACHE / "patch_ids.json").read_text())
        assert ids == test.patch_id.tolist(), "cache was built for another test order: delete results/robustness/cache"
        data = {c: np.load(CACHE / f"{c}.npy", mmap_mode="r") for c in CONDITIONS}
        dev, checks, t0 = torch.device("cuda"), [], time.time()
        jobs = [(m, k) for m in RUNS for k in DRAWS if run_dir(m, k)]
        print(f"{len(jobs)} saved models, {len(CONDITIONS)} conditions, {len(ids)} test images", flush=True)
        for i, (m, k) in enumerate(jobs, 1):
            root, d = run_dir(m, k)
            od = out_dir(m, k)
            if all((od / f"preds_{c}.csv").exists() for c in CONDITIONS):
                continue
            cfg = load_config(d / "config.yaml")
            assert not cfg["augment"].get("resize"), "this script assumes native 224 px tiles"
            model = HSRLNet(n_classes=2, **{**cfg["model"], "pretrained": False}).to(dev)
            model.load_state_dict(torch.load(d / "model_final.pt", map_location=dev))
            model.eval()
            amp = {"bf16": torch.bfloat16, "fp16": torch.float16, "none": None}[cfg.get("amp", "bf16")]
            od.mkdir(parents=True, exist_ok=True)
            for c in CONDITIONS:
                probs = []
                with torch.no_grad():
                    for s in range(0, len(ids), batch_size):
                        x = to_input(np.asarray(data[c][s:s + batch_size])).to(dev, non_blocking=True)
                        with torch.autocast("cuda", dtype=amp or torch.float32, enabled=amp is not None):
                            logits = model.classify(model.features(x))
                        probs.append(F.softmax(logits.float(), 1).cpu())
                p = torch.cat(probs).numpy()
                pd.DataFrame({"patch_id": ids, "prob_0": p[:, 0], "prob_1": p[:, 1]}).to_csv(od / f"preds_{c}.csv",
                                                                                           index=False)
                if c == "clean":
                    saved = pd.read_csv(d / f"preds_{RUNS[m][1]}_test.csv").set_index("patch_id")
                    checks.append({"method": m, "draw": k, "run": f"{root}/{d.name}",
                                   "max_abs_diff_clean_vs_saved": float(np.abs(saved.loc[ids, "prob_1"].to_numpy()
                                                                                - p[:, 1]).max())})
            del model
            torch.cuda.empty_cache()
            print(f"[{i}/{len(jobs)}] {m} draw {k}  ({time.time() - t0:.0f}s)", flush=True)
        if checks:
            OUT.mkdir(parents=True, exist_ok=True)
            f = OUT / "clean_identity_check.csv"
            old = pd.read_csv(f) if f.exists() else pd.DataFrame()
            pd.concat([old, pd.DataFrame(checks)]).to_csv(f, index=False)
            print(f"clean condition vs saved predictions: max |diff| "
                  f"{max(c['max_abs_diff_clean_vs_saved'] for c in checks):.4g}")
    finally:
        LOCK.unlink(missing_ok=True)


# ------------------------------------------------------------------------------------------------ readings (CPU)
def scores(p1, y, q):
    pred = (p1 > 0.5).astype(int)
    pc = np.clip(np.where(y == 1, p1, 1 - p1), 1e-7, 1)
    return {"bal": 100 * np.mean([(pred[y == c] == c).mean() for c in (0, 1)]), "acc": 100 * (pred == y).mean(),
            "nll": float(-np.log(pc).mean()), "soft_brier": float(np.mean((p1 - q) ** 2)),
            "conf": 100 * float(np.maximum(p1, 1 - p1).mean())}


def per_condition(lab):
    rows = []
    for m in RUNS:
        for k in DRAWS:
            od = out_dir(m, k)
            if od is None:
                continue
            for c in CONDITIONS:
                f = od / f"preds_{c}.csv"
                if not f.exists():
                    continue
                p = pd.read_csv(f)
                L = lab.loc[p.patch_id]
                y, q = L.majority_label.to_numpy().astype(int), (L.votes_g4 / L.n_readers).to_numpy()
                rows.append({"method": m, "draw": k, "condition": c, **scores(p.prob_1.to_numpy(), y, q)})
    return pd.DataFrame(rows, columns=["method", "draw", "condition", "bal", "acc", "nll", "soft_brier", "conf"])


def per_draw(C):
    """One row per method and draw: clean scores, means over the 9 shifted conditions, and the drop."""
    rows = []
    for (m, k), g in C.groupby(["method", "draw"]):
        g = g.set_index("condition")
        if not set(CONDITIONS) <= set(g.index):
            continue
        s = g.loc[SHIFTED]
        rows.append({"method": m, "draw": k, "clean_bal": g.loc["clean", "bal"], "shift_bal": s.bal.mean(),
                     "drop_bal": g.loc["clean", "bal"] - s.bal.mean(), "clean_nll": g.loc["clean", "nll"],
                     "shift_nll": s.nll.mean(), "shift_acc": s.acc.mean(), "shift_soft_brier": s.soft_brier.mean(),
                     "shift_conf": s.conf.mean()})
    return pd.DataFrame(rows)


RULES = {"R1 robustness (drop in BA)": ("drop_bal", "drop ≤ −1.0, smaller in ≥ 8/10",
                                         lambda s: s["mean"] <= -1.0 and s["lower"] >= 8),
         "R2 shifted BA": ("shift_bal", "≥ +1.0, higher in ≥ 8/10", lambda s: s["mean"] >= 1.0 and s["higher"] >= 8),
         "R3 shifted NLL": ("shift_nll", "lower in ≥ 8/10", lambda s: s["lower"] >= 8)}


def readings(D):
    rows = []
    for a, b, role in PAIRS:
        A = D[D.method == a].set_index("draw").reindex(DRAWS)
        B = D[D.method == b].set_index("draw").reindex(DRAWS)
        for name, (col, rule, ok) in RULES.items():
            row = {"pair": f"{a} − {b}", "role": role, "reading": name, "rule": rule}
            if col not in A or A[col].isna().any() or B[col].isna().any():
                rows.append({**row, "verdict": "incomplete"})
                continue
            s = paired(A[col], B[col])
            rows.append({**row, "mean": round(s["mean"], 3), "ci95": f"[{s['ci_lo']:+.3f}, {s['ci_hi']:+.3f}]",
                         "higher/lower": f"{s['higher']}/{s['lower']}", "p": round(s["sign_p"], 4),
                         "verdict": "PASS" if ok(s) else "no"})
    return pd.DataFrame(rows)


def peterson_verdict(R):
    """Supported only if the primary pair passes R1 or R3 and a secondary pair moves the same way (mean sign)."""
    if (R.verdict == "incomplete").any():
        return "incomplete"
    P = R[R.role == "primary"].set_index("reading")
    hits = [r for r in ("R1 robustness (drop in BA)", "R3 shifted NLL") if P.loc[r, "verdict"] == "PASS"]
    if not hits:
        return "not supported (the primary pair passes neither R1 nor R3)"
    S = R[(R.role == "secondary") & R.reading.isin(hits)]
    same = S[S["mean"] < 0]          # R1 and R3: lower is better
    if same.empty:
        return f"not supported (primary passes {', '.join(hits)}, but no secondary pair moves the same way)"
    return (f"supported (primary passes {', '.join(hits)}; same direction in "
            f"{', '.join(sorted(set(same.pair)))})")


def context_note(D):
    """Descriptive, not a reading: how much of each pair's shifted NLL gap was already there on the clean test set."""
    lines = ["## Context (descriptive, not a pre-registered reading)\n",
             "NLL gap on the clean test set vs on the shifted sets (mean over draws, a − b). If the two are close, the "
             "lower shifted NLL comes from better calibration overall rather than extra robustness to the shifts.\n"]
    for a, b, _ in PAIRS:
        A, B = D[D.method == a].set_index("draw"), D[D.method == b].set_index("draw")
        k = A.index.intersection(B.index)
        if len(k) == 0:
            continue
        dc = (A.loc[k, "clean_nll"] - B.loc[k, "clean_nll"]).mean()
        ds = (A.loc[k, "shift_nll"] - B.loc[k, "shift_nll"]).mean()
        lines.append(f"- {a} − {b}: clean NLL {dc:+.3f}, shifted NLL {ds:+.3f}")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--infer", action="store_true")
    ap.add_argument("--examples", action="store_true")
    args = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if args.examples:
        return examples()
    if args.infer:
        return infer()
    lab = pd.read_csv(LABELS).set_index("patch_id")
    C = per_condition(lab)
    if C.empty:
        sys.exit("no robustness predictions yet: run `python -I analysis/robustness_check.py --infer` first")
    D = per_draw(C)
    R = readings(D)
    OUT.mkdir(parents=True, exist_ok=True)
    C.to_csv(OUT / "per_condition.csv", index=False, float_format="%.6f")
    D.to_csv(OUT / "per_draw.csv", index=False, float_format="%.6f")
    R.to_csv(OUT / "readings.csv", index=False)
    M = D.groupby("method", sort=False)[[c for c in D.columns if c not in ("method", "draw")]].mean()
    M = M.reindex([m for m in RUNS if m in M.index]).rename(index=NAMES).round(3).reset_index()
    W = C.groupby(["method", "condition"]).bal.mean().unstack().reindex(columns=CONDITIONS)
    W = W.reindex([m for m in RUNS if m in W.index]).rename(index=NAMES).round(1).reset_index()
    md = ["# D62 robustness to synthetic shifts (additional analysis, not part of the professor's plan)\n",
          "Pre-registered in ASSUMPTIONS.md (D62) before any model was run. MHIST official split, 10 draws, final saved "
          "models; no training. The shifts are synthetic changes of the test images (stain, colour, blur), NOT images "
          "from a new hospital or scanner. Test labels and votes are used only to score.\n",
          "## Mean over draws\n",
          "clean / shift = clean test set / mean over the 9 shifted conditions; drop = clean BA − shifted BA; NLL = "
          "cross-entropy against the majority label; soft Brier against the clean vote share; conf = mean confidence.\n",
          md_table(M, floatfmt=3), "",
          "## Balanced accuracy by condition (mean over draws)\n", md_table(W, floatfmt=1), "",
          "## Pre-registered readings (p = exact two-sided sign test)\n", md_table(R), "",
          f"**Peterson's robustness claim, on these synthetic shifts: {peterson_verdict(R)}.**\n",
          context_note(D)]
    (OUT / "verdict.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
