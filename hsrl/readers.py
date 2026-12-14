"""Reader models (D52): one output per pathologist instead of one output for the vote share.

method=reader_heads. Supervised training on the labelled set with the supervised baseline's schedule, but the target
is each pathologist's own vote: for a labelled patch, the loss is the mean binary cross-entropy over the pathologists
who labelled it. This is the only place where reader identity enters as "who said what" ("Who said what", Guan et al.
2018; the pilot's annotator-aware classifier, REPORT section 9). With every head tied it is exactly soft-label training.

reader_heads.mode
  heads  one linear head per pathologist on the backbone features
  bias   one shared linear output s(x) and, per pathologist, a scale and a bias: logit_r = a_r * s(x) + b_r
Prediction (no reader information about the test patch is used): the mean of the pathologists' predicted G4/5
probabilities, over the pathologists that have at least one vote in the labelled set. It is returned as two-class
log-probabilities, so the ordinary prediction and evaluation code applies unchanged.

LEAKAGE RULE: votes are read from ctx.data.labelled only (they already carry the vote mode: linked or permuted).
"""
import time

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F

from . import stages
from .models import HSRLNet

MODES = ("heads", "bias")


def vote_matrix(data):
    """(N, R) int votes of the labelled table, -1 = this pathologist did not label the patch."""
    rc = [c for c in data.reader_cols if c in data.labelled]
    V = data.labelled[rc].fillna(-1).to_numpy(np.int64)
    if not (V >= 0).any():
        raise ValueError("reader_heads needs reader identities (vote_mode linked or permuted; MHIST has none)")
    return V


def reader_loss(logits, v):
    """Mean over patches of the mean binary cross-entropy over the pathologists who labelled the patch.
    logits (B, R); v (B, R) in {0, 1} with -1 = no vote."""
    m = (v >= 0).float()
    per = F.binary_cross_entropy_with_logits(logits, v.clamp(min=0).float(), reduction="none") * m
    return (per.sum(1) / m.sum(1).clamp(min=1)).mean()


class ReaderNet(HSRLNet):
    """HSRLNet (f, g, h created first, so their initialisation is unchanged) plus the reader outputs. h is unused."""

    def __init__(self, n_readers, mode="heads", active=None, **model_cfg):
        super().__init__(n_classes=2, **model_cfg)
        if mode not in MODES:
            raise ValueError(f"reader_heads.mode={mode}")
        self.mode, d = mode, self.f.num_features
        if mode == "heads":
            self.r = nn.Linear(d, n_readers)
        else:
            self.s = nn.Linear(d, 1)
            self.scale = nn.Parameter(torch.ones(n_readers))
            self.bias = nn.Parameter(torch.zeros(n_readers))
        active = np.ones(n_readers, bool) if active is None else np.asarray(active, bool)
        self.register_buffer("active", torch.as_tensor(active))

    def reader_params(self):
        return list(self.r.parameters()) if self.mode == "heads" else [*self.s.parameters(), self.scale, self.bias]

    def reader_logits(self, feats):
        feats = feats.float()
        return self.r(feats) if self.mode == "heads" else self.s(feats) * self.scale + self.bias

    def classify(self, feats):
        p = torch.sigmoid(self.reader_logits(feats))[:, self.active].mean(1).clamp(1e-6, 1 - 1e-6)
        return torch.stack([torch.log1p(-p), torch.log(p)], 1)      # softmax of this is (1 - p, p)


def build_model(cfg, data):
    V = vote_matrix(data)
    return ReaderNet(V.shape[1], cfg.get("reader_heads", {}).get("mode", "heads"), (V >= 0).any(0), **cfg["model"])


@torch.no_grad()
def predict_readers(ctx, model, df, batch_size=128):
    """Each pathologist's predicted G4/5 probability for every image of df (model outputs only)."""
    model.eval()
    dl = stages.make_loader(ctx, df, train=False, batch_size=batch_size, stream=12)
    out = []
    for b in dl:
        with ctx.autocast():
            feats = model.features(b["image"].to(ctx.device, non_blocking=True))
        out.append(torch.sigmoid(model.reader_logits(feats)).cpu())
        ctx.thermal.step("predict")
    P = torch.cat(out).numpy()
    return pd.DataFrame({"patch_id": df.patch_id.to_numpy(), **{f"p_{c}": P[:, i] for i, c in enumerate(ctx.data.reader_cols)}})


def run(ctx, model, metrics, hook, evaluate_stage):
    c = ctx.cfg["supervised"]                       # the supervised baseline's schedule, optimiser and batch size
    lab = ctx.data.labelled
    V = torch.as_tensor(vote_matrix(ctx.data))
    stages.set_trainable(model, f=True, g=False, h=False)
    # same loader as the supervised baseline (stream 4): identical batches and augmentations for a given seed
    tgt = stages.hard_or_soft_targets(lab, "soft", ctx.data.n_classes)
    dl = stages.make_loader(ctx, lab, train=True, batch_size=c["batch_size"], targets=lab.label.clip(lower=0), soft=tgt,
                            shuffle=True, stream=4)
    # bias mode: the 12 per-pathologist scalars get their own learning rate (D52 amendment). At the backbone's 1e-4 AdamW
    # moves a scalar by at most about 1e-4 per step, about 0.05 over a run, too little to learn a reader's offset.
    if model.mode == "bias":
        groups = [{"params": [*model.f.parameters(), *model.s.parameters()], "lr": c["lr"]},
                  {"params": [model.scale, model.bias], "lr": ctx.cfg["reader_heads"].get("lr_reader", c["lr"])}]
    else:
        groups = [{"params": [*model.f.parameters(), *model.reader_params()], "lr": c["lr"]}]
    opt = torch.optim.AdamW(groups, lr=c["lr"], weight_decay=c["weight_decay"])
    history = []
    for ep in range(c["epochs"]):
        model.train()
        t0, losses = time.time(), []
        for b in dl:
            x = b["image"].to(ctx.device, non_blocking=True)
            with ctx.autocast():
                feats = model.features(x)
            loss = reader_loss(model.reader_logits(feats), V[b["idx"]].to(ctx.device))
            opt.zero_grad(set_to_none=True)
            loss.backward()
            opt.step()
            losses.append(loss.item())
            ctx.write_log(stage="reader_heads", epoch=ep, step=ctx.global_step, loss=loss.item(), lr=c["lr"])
            ctx.global_step += 1
            ctx.thermal.step("reader_heads")
        history.append({"epoch": ep, "loss": float(np.mean(losses)), "sec": time.time() - t0})
        print(f"[reader_heads] epoch {ep} loss {history[-1]['loss']:.4f}", flush=True)
        if hook:
            hook("reader_heads", ep, model)
    metrics["reader_heads"] = history
    metrics["reader_model"] = {"mode": model.mode, "readers": list(ctx.data.reader_cols),
                               "active": model.active.cpu().numpy().astype(int).tolist(),
                               "votes_per_reader": (V >= 0).sum(0).tolist(),
                               "params": sum(p.numel() for p in model.reader_params())}
    if model.mode == "bias":
        metrics["reader_model"].update(scale=model.scale.detach().cpu().tolist(), bias=model.bias.detach().cpu().tolist())
    evaluate_stage(ctx, model, "reader_heads", metrics)
    predict_readers(ctx, model, ctx.data.test).to_csv(ctx.run_dir / "preds_readers_test.csv", index=False)
