"""Tests for the reader models (D52, hsrl/readers.py). CPU only, no pretrained weights."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pytest
import torch
import torch.nn.functional as F

from hsrl.losses import soft_cross_entropy
from hsrl.readers import ReaderNet, reader_loss

MODEL = {"backbone": "efficientnet_b2", "pretrained": False, "proj_hidden": None, "proj_dim": 128}


def test_reader_loss_ignores_missing_votes():
    logits = torch.tensor([[2.0, -1.0, 0.5], [0.3, 0.3, 9.0]])
    v = torch.tensor([[1, 0, -1], [1, 0, -1]])
    bce = lambda z, t: F.binary_cross_entropy_with_logits(torch.tensor(z), torch.tensor(t)).item()
    want = ((bce(2.0, 1.0) + bce(-1.0, 0.0)) / 2 + (bce(0.3, 1.0) + bce(0.3, 0.0)) / 2) / 2
    assert reader_loss(logits, v).item() == pytest.approx(want, abs=1e-6)
    changed = logits.clone()
    changed[:, 2] = -50.0                                  # the reader without a vote has no influence
    assert reader_loss(changed, v).item() == pytest.approx(want, abs=1e-6)


def test_tied_heads_equal_soft_label_training():
    g = torch.Generator().manual_seed(0)
    z = torch.randn(8, generator=g)                        # one shared logit per patch
    v = torch.randint(0, 2, (8, 5), generator=g)
    v[0, 3:] = -1
    v[5, 0] = -1
    m = (v >= 0).float()
    q = (v.clamp(min=0) * m).sum(1) / m.sum(1)
    soft = soft_cross_entropy(torch.stack([torch.zeros(8), z], 1), torch.stack([1 - q, q], 1))
    assert reader_loss(z[:, None].expand(8, 5), v).item() == pytest.approx(soft.item(), abs=1e-6)


@pytest.mark.parametrize("mode", ["heads", "bias"])
def test_prediction_is_the_mean_of_the_active_readers(mode):
    torch.manual_seed(0)
    net = ReaderNet(6, mode, active=[True, True, False, True, True, True], **MODEL).eval()
    feats = torch.randn(4, net.f.num_features)
    if mode == "bias":
        with torch.no_grad():
            net.bias.copy_(torch.tensor([0.5, -0.5, 3.0, 0.0, 1.0, -1.0]))
    p_r = torch.sigmoid(net.reader_logits(feats))
    assert p_r.shape == (4, 6)
    probs = F.softmax(net.classify(feats), 1)
    want = p_r[:, [0, 1, 3, 4, 5]].mean(1)
    assert torch.allclose(probs[:, 1], want, atol=1e-6) and torch.allclose(probs.sum(1), torch.ones(4), atol=1e-6)
    n = sum(p.numel() for p in net.reader_params())
    assert n == (6 * (net.f.num_features + 1) if mode == "heads" else net.f.num_features + 1 + 12)


def test_unknown_mode():
    with pytest.raises(ValueError):
        ReaderNet(6, "crowd", **MODEL)
