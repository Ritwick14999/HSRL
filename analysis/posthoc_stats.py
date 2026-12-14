"""Shared statistics for the post-hoc presentation analyses (D60): paired summaries, exact sign test, and agreement
with a pathologist panel from MHIST vote counts. Pure functions; reads only the MHIST annotation file."""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]


def sign_p(diff):
    """Two-sided exact sign test on paired differences; zero differences are dropped (standard)."""
    d = np.asarray(diff, dtype=float)
    up, down = int((d > 0).sum()), int((d < 0).sum())
    if up + down == 0:
        return 1.0
    return float(stats.binomtest(up, up + down, 0.5, alternative="two-sided").pvalue)


def paired(a, b):
    """Paired summary of a - b: mean, 95% t-interval, counts higher/lower/tied, sign-test p."""
    d = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    n = len(d)
    m = float(d.mean())
    se = float(d.std(ddof=1) / np.sqrt(n)) if n > 1 else float("nan")
    t = float(stats.t.ppf(0.975, n - 1)) if n > 1 else float("nan")
    return dict(n=n, mean=m, ci_lo=m - t * se, ci_hi=m + t * se, higher=int((d > 0).sum()), lower=int((d < 0).sum()),
                ties=int((d == 0).sum()), sign_p=sign_p(d))


def panel_agreement(k, pred_ssa, n_readers=7):
    """Agreement with the majority of the other six readers, averaged over which reader is left out.

    k: SSA votes out of 7 per image; pred_ssa: 0/1 per image. The left-out reader is an SSA voter with probability
    k/7. A 3-3 tie among the remaining six counts as half agreement. Applied to the left-out reader's own vote this
    gives the single-pathologist reference (REPORT §12.17: 78.1% on the official test set)."""
    k = np.asarray(k, dtype=float)
    pred = np.asarray(pred_ssa, dtype=float)
    out = np.zeros(len(k))
    for drop_ssa, w in ((1.0, k / n_readers), (0.0, (n_readers - k) / n_readers)):
        c = k - drop_ssa
        maj = np.where(c >= 4, 1.0, np.where(c <= 2, 0.0, np.nan))
        out += w * np.where(np.isnan(maj), 0.5, (pred == maj).astype(float))
    return float(out.mean())


def pathologist_agreement(k, n_readers=7):
    """A single pathologist (the left-out one) against the majority of the other six; tie = half."""
    k = np.asarray(k, dtype=float)
    out = np.zeros(len(k))
    for drop_ssa, w in ((1.0, k / n_readers), (0.0, (n_readers - k) / n_readers)):
        c = k - drop_ssa
        maj = np.where(c >= 4, 1.0, np.where(c <= 2, 0.0, np.nan))
        out += w * np.where(np.isnan(maj), 0.5, (drop_ssa == maj).astype(float))
    return float(out.mean())


def mhist_test_votes():
    ann = pd.read_csv(ROOT / "data" / "mhist" / "annotations.csv")
    ann["patch_id"] = ann["Image Name"].str.replace(".png", "", regex=False)
    ann["k"] = ann["Number of Annotators who Selected SSA (Out of 7)"].astype(int)
    return ann[ann.Partition == "test"].set_index("patch_id")[["k"]]


def fmt_p(p):
    return "< 0.001" if p < 0.001 else f"{p:.3f}"
