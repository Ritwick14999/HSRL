"""Tests for the D49 Stage I options (Batch 16): agreement weighting, InML (Huai et al. 2018), supported ordering with
'not_contradicted' / 'random_drop' selection and free (unfiltered) terms. CPU only, synthetic inputs."""
import itertools
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np
import pytest
import torch
import torch.nn.functional as F

from hsrl.losses import (AgreementWeightedLoss, HSRLLoss, InMLTripletLoss, SupportedOrderingLoss, build_structural_loss,
                         hsrl_hinges, sq_dist)
from hsrl.agreement import PAIR_ROLES, counts_bounds

ORD = {1: ("ap", "an"), 2: ("ap", "nc"), 3: ("ap", "ac")}


def _batch(T=64, seed=0, R=7):
    """Synthetic tuples with MHIST-like counts-only votes (k of 7 readers) and the exact Fréchet bounds."""
    g = torch.Generator().manual_seed(seed)
    z = F.normalize(torch.randn(4 * T, 8, generator=g), dim=1).requires_grad_(True)
    tuples = {r: torch.arange(i * T, (i + 1) * T) for i, r in enumerate("apnc")}
    k = {r: torch.randint(0, R + 1, (T,), generator=g).double() for r in "apnc"}
    q = {r: (k[r] / R).float() for r in "apnc"}
    L, U = {}, {}
    for p, (u, v) in PAIR_ROLES.items():
        lo, hi = counts_bounds(k[u].numpy() / R, k[v].numpy() / R)
        L[p], U[p] = torch.as_tensor(lo, dtype=torch.float32), torch.as_tensor(hi, dtype=torch.float32)
    meta = {"L": L, "U": U, "q": q, "k": {r: k[r].numpy() for r in "apnc"}, "R": {r: np.full(T, R) for r in "apnc"},
            "gen": torch.Generator().manual_seed(1), "labels": torch.zeros(4 * T, dtype=torch.long)}
    return z, tuples, meta


def test_not_contradicted_keeps_all_but_contradicted():
    z, tuples, meta = _batch()
    ref = hsrl_hinges(z, tuples, 1.0, 0.5, 0.5)
    _, lg = SupportedOrderingLoss(select="not_contradicted")(z, tuples, meta)
    n_contra = 0
    for k, (x, y) in ORD.items():
        contra = meta["L"][y] > meta["U"][x] + 1e-6
        n_contra += int(contra.sum())
        assert torch.equal(lg[f"kept{k}"], (~contra).float())
        assert torch.allclose(lg[f"t{k}"], ref[f"t{k}"] * (~contra).float())
    assert n_contra > 0                       # the synthetic batch does contain contradicted orderings


def test_random_drop_matches_the_number_dropped():
    z, tuples, meta = _batch(seed=3)
    _, lg_c = SupportedOrderingLoss(select="not_contradicted")(z, tuples, meta)
    _, lg_r = SupportedOrderingLoss(select="random_drop")(z, tuples, meta)
    for k in ORD:
        assert lg_r[f"kept{k}"].sum() == lg_c[f"kept{k}"].sum()


def test_free_term_is_unfiltered_and_others_certified():
    z, tuples, meta = _batch(seed=5)
    ref = hsrl_hinges(z, tuples, 1.0, 0.5, 0.5)
    _, lg = SupportedOrderingLoss(free_terms=[2])(z, tuples, meta)
    assert torch.allclose(lg["t2"], ref["t2"]) and lg["kept2"].min() == 1
    for k in (1, 3):
        x, y = ORD[k]
        cert = (meta["L"][x] > meta["U"][y] + 1e-6).float()
        assert torch.allclose(lg[f"t{k}"], ref[f"t{k}"] * cert)
    with pytest.raises(ValueError):
        SupportedOrderingLoss(terms=(1, 3), free_terms=[2])
    with pytest.raises(ValueError):
        SupportedOrderingLoss(free_terms=[2], margin="gap")


def test_existing_select_modes_unchanged_by_new_arguments():
    """The D45/D47 modes give the same hinges with the default free_terms as before (no free terms, same RNG use)."""
    for sel in ("certified", "random", "confidence"):
        z, tuples, meta = _batch(seed=7)
        a, lg_a = SupportedOrderingLoss(select=sel)(z, tuples, meta)
        z, tuples, meta = _batch(seed=7)
        b, lg_b = SupportedOrderingLoss(select=sel, free_terms=())(z, tuples, meta)
        assert torch.equal(a, b) and all(torch.equal(lg_a[f"kept{k}"], lg_b[f"kept{k}"]) for k in ORD)


def test_agreement_weights_average_one_and_reduce_to_hsrl():
    z, tuples, meta = _batch(seed=2)
    ref = hsrl_hinges(z, tuples, 1.0, 0.5, 0.5)
    _, lg = AgreementWeightedLoss()(z, tuples, meta)
    for k, roles in AgreementWeightedLoss.TERM_ROLES.items():
        w = torch.stack([(2 * meta["q"][r] - 1).abs() for r in roles]).mean(0)
        assert torch.allclose(lg[f"t{k}"], ref[f"t{k}"] * w / w.mean())
    # equal votes everywhere -> every weight is 1 -> exactly HSRL's loss
    for r in "apnc":
        meta["q"][r] = torch.full_like(meta["q"][r], 6 / 7)
    val, _ = AgreementWeightedLoss()(z, tuples, meta)
    hs, _ = HSRLLoss()(z, tuples)
    assert torch.allclose(val, hs)


def test_inml_worked_example():
    # q_a = 4/7, q_p = 1, q_n = 3/7, q_c = 0: (a;p,n) -> n nearer; (a;p,c) -> p nearer; (a;n,c) -> n nearer
    z = F.normalize(torch.randn(4, 8, generator=torch.Generator().manual_seed(0)), dim=1)
    tup = {r: torch.tensor([i]) for i, r in enumerate("apnc")}
    q = {"a": torch.tensor([4 / 7]), "p": torch.tensor([1.0]), "n": torch.tensor([3 / 7]), "c": torch.tensor([0.0])}
    val, lg = InMLTripletLoss()(z, tup, {"q": q})
    d = lambda u, v: sq_dist(z[tup[u]], z[tup[v]])
    expect = F.relu(d("a", "n") - d("a", "p") + 1) + F.relu(d("a", "p") - d("a", "c") + 1) + F.relu(d("a", "n") - d("a", "c") + 1)
    assert torch.allclose(val, expect.mean())
    assert all(lg[f"enf_{t}"].item() == 1 for t in ("apn", "apc", "anc"))
    # a at the midpoint of p and n: that triplet is not enforced
    q = {"a": torch.tensor([0.5]), "p": torch.tensor([1.0]), "n": torch.tensor([0.0]), "c": torch.tensor([0.0])}
    _, lg = InMLTripletLoss()(z, tup, {"q": q})
    assert lg["enf_apn"].item() == 0 and lg["enf_apc"].item() == 0 and lg["enf_anc"].item() == 0   # n, c tied as well


def test_inml_rule_equals_the_papers_four_subsets():
    """Huai et al. Eqs. 2-3: sort c descending; for a triplet (i; j, k) with c_j > c_k, R1 (c_i > c_j > c_k) and
    R3 (c_j > c_i > (c_j + c_k)/2) put i closer to j, R2 (c_j > c_k > c_i) and R4 ((c_j + c_k)/2 > c_i > c_k) closer
    to k. Our rule (nearer probability) must agree on every triplet of distinct values and be symmetric in (j, k)."""
    for ci, cj, ck in itertools.permutations(range(8), 3):     # vote counts out of 7: exact integer arithmetic
        if cj < ck:
            continue
        if ci > cj or cj > ci and 2 * ci > cj + ck:
            paper = "j"
        elif ck > ci or cj + ck > 2 * ci > 2 * ck:
            paper = "k"
        else:
            paper = None                       # c_i exactly at the midpoint: in no subset
        # the loss itself, on vote fractions (float32, as in training)
        q = {"a": torch.tensor([ci / 7]), "p": torch.tensor([cj / 7]), "n": torch.tensor([ck / 7]), "c": torch.tensor([ck / 7])}
        z = F.normalize(torch.randn(4, 4, generator=torch.Generator().manual_seed(ci * 64 + cj * 8 + ck)), dim=1)
        tup = {r: torch.tensor([i]) for i, r in enumerate("apnc")}
        _, lg = InMLTripletLoss()(z, tup, {"q": q})
        d = lambda u, v: sq_dist(z[tup[u]], z[tup[v]])
        expect = {"j": F.relu(d("a", "p") - d("a", "n") + 1), "k": F.relu(d("a", "n") - d("a", "p") + 1), None: torch.zeros(1)}
        assert lg["enf_apn"].item() == (paper is not None), (ci, cj, ck)
        assert torch.allclose(lg["inml_apn"], expect[paper]), (ci, cj, ck)


@pytest.mark.parametrize("cfg", [{"loss": "agree_weighted"}, {"loss": "inml"},
                                 {"loss": "supported", "select": "not_contradicted"},
                                 {"loss": "supported", "select": "random_drop"},
                                 {"loss": "supported", "free_terms": [2]},
                                 {"loss": "joint", "joint_model": "relax"}])
def test_stage1_interface(cfg):
    """What stages.stage1 reads from every loss: the scalar, d_* and t1-t3 per tuple, finite gradients."""
    loss_fn = build_structural_loss({"alpha": 1.0, "beta": 0.5, "gamma": 0.5, **cfg})
    assert getattr(loss_fn, "needs_votes", False)
    z, tuples, meta = _batch(T=16, seed=11)
    loss, lg = loss_fn(z, tuples, meta)
    loss.backward()
    assert torch.isfinite(loss) and torch.isfinite(z.grad).all()
    for k in ("d_ap", "d_an", "d_nc", "d_ac", "t1", "t2", "t3"):
        assert lg[k].shape == (16,)
