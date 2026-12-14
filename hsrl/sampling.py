"""Supported-order tuple sampling (supervisor's plan §5, D50), as a Stage I structural-loss module.

Plan §5: "Use fixed tuple sampling first ... If supported-order sampling is later introduced, compare it separately with
the same sampling applied to the original structural loss." Here the tuples are chosen so that the votes guarantee
HSRL's orderings, and HSRL's original loss (Eq. 5, all three terms, fixed margins) is applied to them:
  p  HSRL's own choice (random same-class sample, from hsrl/mining.py; the mining RNG stream is unchanged)
  n  the nearest different-class sample j whose ordering s_ap > s_aj the votes certify (L_ap > U_aj)
  c  the second-nearest such sample
so terms 1 (s_ap > s_an) and 3 (s_ap > s_ac) are certified on every tuple; term 2 (s_ap > s_nc) is not filtered (the
original loss). Anchors with fewer than two certified negatives get no tuple. Bounds are the counts-only Fréchet
bounds (common panel, exact on MHIST); other vote modes are refused. Labelled-set votes only (LEAKAGE RULE).
The per-tuple log covers the sampled tuples, not HSRL's mined ones, so runs must set stage1.log_tuples=false.
base='interval' (D50 amendment, plan §5 "compare it separately with the same sampling applied to the original
structural loss"): the plan's interval loss (§3) on the six pairs of the sampled tuples, bounds recomputed for them.
"""
import torch
import torch.nn as nn

from .agreement import PAIR_ROLES
from .losses import CERT_EPS, HSRLLoss, IntervalLoss, TuplePairLoss
from .mining import pairwise_sq_dist


@torch.no_grad()
def supported_negatives(z, y, a, p, q_batch, known):
    """Nearest and second-nearest certified negatives per anchor. Returns (n, c, valid, n_certified)."""
    D = pairwise_sq_dist(z.detach().float())
    qa, qp = q_batch[a], q_batch[p]
    L_ap = (qa + qp - 1).abs()
    U_aj = 1 - (qa[:, None] - q_batch[None, :]).abs()                       # (T, B)
    cand = (y[None, :] != y[a][:, None]) & known[None, :] & (L_ap[:, None] > U_aj + CERT_EPS)
    order = D[a].masked_fill(~cand, float("inf")).argsort(1)
    n_cert = cand.sum(1)
    return order[:, 0], order[:, 1], n_cert >= 2, n_cert


class SupportedSamplingLoss(nn.Module):
    needs_votes = True

    def __init__(self, alpha=1.0, beta=0.5, gamma=0.5, base="hsrl"):
        super().__init__()
        if base not in ("hsrl", "interval"):
            raise ValueError(base)
        self.base = base
        self.hsrl = HSRLLoss(alpha, beta, gamma)
        self.interval = TuplePairLoss(IntervalLoss(), alpha, beta, gamma)

    def forward(self, z, tuples, meta):
        a, p, y = tuples["a"], tuples["p"], meta["labels"]
        q_ap = (meta["q"]["a"] + meta["q"]["p"] - 1).abs()
        if not torch.allclose(meta["L"]["ap"].float(), q_ap.float(), atol=1e-5):
            raise ValueError("supported_sampling uses counts-only bounds; the run's vote mode gives other bounds")
        qb = torch.full((z.shape[0],), float("nan"), device=z.device)
        qb[a] = meta["q"]["a"].float()          # HSRL mining makes every valid batch row an anchor
        n, c, valid, n_cert = supported_negatives(z, y, a, p, qb, ~torch.isnan(qb))
        new = {"a": a[valid], "p": p[valid], "n": n[valid], "c": c[valid]}
        if not valid.any():
            empty = z.new_zeros(0)
            log = {k: empty for k in ("d_ap", "d_an", "d_nc", "d_ac", "t1", "t2", "t3", "loss")}
            return (z * 0.0).sum(), {**log, "cert_sampled": valid.float()}
        if self.base == "hsrl":
            loss, log = self.hsrl(z, new)
        else:   # counts-only Fréchet bounds for the sampled tuples' six pairs (checked above to be the run's bounds)
            L = {pr: (qb[new[u]] + qb[new[v]] - 1).abs() for pr, (u, v) in PAIR_ROLES.items()}
            U = {pr: 1 - (qb[new[u]] - qb[new[v]]).abs() for pr, (u, v) in PAIR_ROLES.items()}
            loss, log = self.interval(z, new, {"L": L, "U": U})
        log["cert_sampled"] = valid.float()     # share of anchors with a sampled tuple (Stage I history: frac_cert_sampled)
        log["cert_n_certified"] = n_cert.float() / max(z.shape[0], 1)
        return loss, log
