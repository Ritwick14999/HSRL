"""Tests for supported-order tuple sampling (D50, hsrl/sampling.py). CPU only, synthetic MHIST-like batches."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np
import pytest
import torch
import torch.nn.functional as F

from hsrl.agreement import PAIR_ROLES, counts_bounds
from hsrl.losses import HSRLLoss, build_structural_loss
from hsrl.mining import mine_tuples, pairwise_sq_dist


def _batch(seed=0, B=32, R=7):
    g = torch.Generator().manual_seed(seed)
    y = torch.tensor([0] * (B // 2) + [1] * (B // 2))
    k = torch.where(y == 1, torch.randint(4, R + 1, (B,), generator=g), torch.randint(0, 4, (B,), generator=g)).double()
    z = F.normalize(torch.randn(B, 8, generator=g), dim=1).requires_grad_(True)
    t = mine_tuples(z, y, "second_nearest", torch.Generator().manual_seed(seed))
    q = (k / R).float()
    meta = {"labels": y, "q": {r: q[t[r]] for r in "apnc"}, "L": {}, "U": {}}
    for p, (u, v) in PAIR_ROLES.items():
        lo, hi = counts_bounds(k[t[u]].numpy() / R, k[t[v]].numpy() / R)
        meta["L"][p], meta["U"][p] = torch.as_tensor(lo, dtype=torch.float32), torch.as_tensor(hi, dtype=torch.float32)
    return z, y, q, t, meta


@pytest.mark.parametrize("seed", [0, 1, 2])
def test_sampled_tuples_are_certified_and_hardest(seed):
    z, y, q, t, meta = _batch(seed)
    loss_fn = build_structural_loss({"loss": "supported_sampling", "alpha": 1.0, "beta": 0.5, "gamma": 0.5})
    loss, lg = loss_fn(z, t, meta)
    from hsrl.sampling import supported_negatives
    n, c, valid, _ = supported_negatives(z, y, t["a"], t["p"], q, torch.ones_like(q, dtype=torch.bool))
    assert valid.float().mean() > 0.3 and torch.equal(lg["cert_sampled"], valid.float())
    D = pairwise_sq_dist(z.detach())
    L = lambda i, j: abs(q[i] + q[j] - 1).item()
    U = lambda i, j: 1 - abs(q[i] - q[j]).item()
    for i in torch.nonzero(valid).flatten().tolist():
        a, p, ni, ci = t["a"][i].item(), t["p"][i].item(), n[i].item(), c[i].item()
        assert y[ni] != y[a] and y[ci] != y[a] and ni != ci and y[p] == y[a]
        assert L(a, p) > U(a, ni) + 1e-6 and L(a, p) > U(a, ci) + 1e-6           # terms 1 and 3 certified
        cert = [j for j in range(len(y)) if y[j] != y[a] and L(a, p) > U(a, j) + 1e-6]
        ranked = sorted(cert, key=lambda j: D[a, j].item())
        assert D[a, ni] == D[a, ranked[0]] and D[a, ci] == D[a, ranked[1]]        # hardest certified negatives
    new = {"a": t["a"][valid], "p": t["p"][valid], "n": n[valid], "c": c[valid]}
    ref, _ = HSRLLoss()(z, new)
    assert torch.allclose(loss, ref)
    loss.backward()
    assert torch.isfinite(z.grad).all()


def test_refuses_non_counts_bounds():
    z, y, q, t, meta = _batch(3)
    meta["L"]["ap"] = meta["L"]["ap"] * 0 + 0.99                     # e.g. linked-reader agreement instead of counts
    with pytest.raises(ValueError):
        build_structural_loss({"loss": "supported_sampling", "alpha": 1.0, "beta": 0.5, "gamma": 0.5})(z, t, meta)


def test_interval_base_on_sampled_tuples():
    from hsrl.losses import IntervalLoss, TuplePairLoss
    from hsrl.sampling import supported_negatives
    z, y, q, t, meta = _batch(4)
    loss, lg = build_structural_loss({"loss": "supported_sampling", "sampling_base": "interval", "alpha": 1.0,
                                      "beta": 0.5, "gamma": 0.5})(z, t, meta)
    n, c, valid, _ = supported_negatives(z, y, t["a"], t["p"], q, torch.ones_like(q, dtype=torch.bool))
    new = {"a": t["a"][valid], "p": t["p"][valid], "n": n[valid], "c": c[valid]}
    L = {pr: (q[new[u]] + q[new[v]] - 1).abs() for pr, (u, v) in PAIR_ROLES.items()}
    U = {pr: 1 - (q[new[u]] - q[new[v]]).abs() for pr, (u, v) in PAIR_ROLES.items()}
    ref, _ = TuplePairLoss(IntervalLoss())(z, new, {"L": L, "U": U})
    assert torch.allclose(loss, ref) and lg["d_ap"].shape == (int(valid.sum()),)
    loss.backward()
    assert torch.isfinite(z.grad).all()
