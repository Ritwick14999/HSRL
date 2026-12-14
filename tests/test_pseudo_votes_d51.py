"""Tests for the vote-preserving Stage III options (D51) and the resumable `--only next` queue. CPU only."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import numpy as np
import pandas as pd

from hsrl.stages import soft_pseudo_targets


def _acc():
    return pd.DataFrame({"patch_id": list("abcd"), "pseudo": [0, 1, 1, 0],
                         "prob_0": [0.9, 0.2, 0.45, 0.5], "prob_1": [0.1, 0.8, 0.55, 0.5]})


def test_soft_pseudo_targets_are_the_model_probabilities():
    t = soft_pseudo_targets(_acc(), 2)
    assert t.dtype == np.float32 and np.allclose(t, _acc()[["prob_0", "prob_1"]].to_numpy(), atol=1e-7)
    assert np.allclose(t.sum(1), 1.0)


def test_temperature_sharpens_without_changing_the_class():
    acc = _acc()
    t = soft_pseudo_targets(acc, 2, temperature=0.5)
    p = acc[["prob_0", "prob_1"]].to_numpy() ** 2
    assert np.allclose(t, p / p.sum(1, keepdims=True), atol=1e-6) and np.allclose(t.sum(1), 1.0, atol=1e-6)
    assert t[0, 0] > 0.9 and t[1, 1] > 0.8                        # more extreme than the input
    assert np.allclose(t[3], [0.5, 0.5])                           # an even split stays even
    assert (t.argmax(1)[:3] == acc.pseudo.to_numpy()[:3]).all()


def test_votes_queue():
    import run_queue as rq
    jobs = rq.votes_jobs()
    names = [j["name"] for j in jobs]
    assert len(jobs) == 90 and len(set(names)) == 90 and all(j["root"] == "mhist_votes" for j in jobs)
    assert names[:10] == [f"f{k}s{k}_pv_all" for k in range(10)]   # the main configuration runs first
    by = {j["name"]: j["args"] for j in jobs}
    assert "stage3.tau=0.0" in by["f3s3_pv_all"] and "stage3.pseudo_targets=soft" in by["f3s3_pv_all"]
    assert "stage3.tau=1.0" in by["f3s3_pv_none"] and "stage3.pseudo_targets=soft" not in by["f3s3_pv_none"]
    assert "stage3.labelled_targets=soft" not in by["f3s3_hard_all"]
    assert "stage1.reuse_from=results/mhist_d10/f7s7_interval" in by["f7s7_interval_pv_all"]
    assert "supervised.then_stage3=true" in by["f0s0_supsoft_pv_all"]
    assert set(rq.NEXT_PARTS) <= set(rq.PARTS) and rq.NEXT_PARTS[0] == "votes"


def test_job_definitions_reload():
    import run_queue as rq
    defs = rq.load_defs()
    assert defs.NEXT_PARTS == rq.NEXT_PARTS and len(defs.votes_jobs()) == 90
