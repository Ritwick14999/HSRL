"""Tests for the FixMatch baseline (D53), the reader / FixMatch / pilot queue parts (D52-D54). CPU only."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import numpy as np
import pytest
import torch
import torch.nn.functional as F
from PIL import Image

from hsrl.fixmatch import fixmatch_loss, strong_transform
from hsrl.utils import load_config


def test_fixmatch_loss_masks_by_confidence():
    logits_l = torch.tensor([[2.0, 0.0], [0.0, 1.0]])
    soft_l = torch.tensor([[1.0, 0.0], [0.0, 1.0]])
    logits_s = torch.tensor([[0.5, 0.2], [0.1, 0.9], [3.0, -1.0]])
    probs_w = torch.tensor([[0.97, 0.03], [0.40, 0.60], [0.02, 0.98]])        # confident, not confident, confident
    loss, ll, lu, mask = fixmatch_loss(logits_l, soft_l, logits_s, probs_w, tau=0.95, lambda_u=2.0)
    assert mask.tolist() == [1.0, 0.0, 1.0]
    ce = F.cross_entropy(logits_s, torch.tensor([0, 1, 1]), reduction="none")
    assert lu.item() == pytest.approx((ce[0] + ce[2]).item() / 3, abs=1e-6)  # mean over the whole unlabelled batch
    assert ll.item() == pytest.approx(F.cross_entropy(logits_l, torch.tensor([0, 1])).item(), abs=1e-6)
    assert loss.item() == pytest.approx(ll.item() + 2.0 * lu.item(), abs=1e-6)


def test_strong_view_shape_and_randomness():
    cfg = load_config(str(ROOT / "configs/fixmatch_mhist.yaml"))
    tf = strong_transform(cfg["augment"], cfg["fixmatch"])
    im = Image.fromarray(np.random.default_rng(0).integers(0, 255, (224, 224, 3), dtype=np.uint8))
    torch.manual_seed(0)
    a, b = tf(im), tf(im)
    assert a.shape == (3, 224, 224) and a.dtype == torch.float32 and not torch.equal(a, b)
    assert (a == 0).flatten(1).all(0).any()                                   # an erased patch (erase_p = 1)


def test_configs():
    fm = load_config(str(ROOT / "configs/fixmatch_mhist.yaml"))
    assert fm["method"] == "fixmatch" and fm["data"]["dataset"] == "mhist" and fm["fixmatch"]["tau"] == 0.95
    rh = load_config(str(ROOT / "configs/readers_gleason.yaml"))
    assert rh["method"] == "reader_heads" and rh["data"]["dataset"] == "gleason" and rh["supervised"]["epochs"] == 35
    pf = load_config(str(ROOT / "configs/pilot_fm_mhist.yaml"))
    assert pf["folds"] == list(range(100)) and pf["seeds"] == [0] and pf["criterion"] == {"pairs": 80, "folds": 80}
    pi = load_config(str(ROOT / "configs/pilot_in_mhist_d100.yaml"))
    assert pi["features_model"] is None and pi["folds"] == pf["folds"] and pi["methods"] == pf["methods"]


def test_queue_parts():
    import run_queue as rq
    r = rq.readers_jobs()
    assert len(r) == 60 and len({j["name"] for j in r}) == 60
    assert {j["config"] for j in r} == {"configs/readers_gleason.yaml"}
    a = {j["name"]: j["args"] for j in r}
    assert "data.vote_mode=permuted" in a["f2s3_rh_bias_permuted"] and "data.vote_seed=3" in a["f2s3_rh_bias_permuted"]
    assert "data.vote_mode=linked" in a["f2s3_rh_heads_linked"] and "reader_heads.mode=heads" in a["f2s3_rh_heads_linked"]
    assert [j["name"] for j in rq.fixmatch_jobs()] == [f"f{k}s{k}_fixmatch" for k in range(10)]
    assert {"votes", "votes_retry", "readers", "fixmatch", "fm_pilot", "retry_all"} <= set(rq.PARTS)
    assert set(rq.NEXT_PARTS) <= set(rq.PARTS)
