"""FixMatch baseline (D53; Sohn et al., NeurIPS 2020) with our backbone, data, splits and evaluation.

method=fixmatch. One network f + h (EfficientNet-B2, ImageNet weights; g unused), trained from the start on
  labelled batch      B images, weak augmentation (our standard training transform), cross-entropy to their targets
  unlabelled batch    mu * B pool images, each seen twice: a weak view (pseudo-label = arg max of the model's prediction,
                      no gradient) and a strong view (weak + RandAugment + random erasing, the Cutout analogue)
  loss = CE_labelled + lambda_u * mean over the unlabelled batch of [max prob >= tau] * CE(strong view, pseudo-label)
Constant learning rate (as our supervised baseline), no EMA model; the model after the last step is evaluated (A2.12).

D57 options (additional experiment "FixMatch+"; every one is off by default, so D53's configs run the same code path
and the same random stream as before):
  ema_decay      > 0: keep an exponential moving average of the weights (and copy the buffers) and evaluate it
                 instead of the last-step model (the FixMatch paper's evaluation). Training is unchanged.
  schedule       "cosine": learning rate lr * cos(7 pi k / (16 K)) at step k of K (the FixMatch paper's decay).
  dist_align     true: distribution alignment (ReMixMatch) of the weak-view probabilities before the threshold:
                 p <- normalise(p * prior / running mean of p over the last `dist_align_window` batches). The prior is
                 the mean vote share of the LABELLED images only (LEAKAGE RULE), so no unlabelled or test vote is used.

D59 option (additional experiment "VoteMatch"; off by default, so D53 and D57 configs run the same code path):
  uncertain_weight  > 0: for unlabelled images whose weak-view confidence is BELOW tau (the ones FixMatch ignores),
                 add uncertain_weight * KL(p_weak || p_strong), p_weak = the (aligned) weak-view distribution with no
                 gradient and no sharpening. The model learns to give the same, possibly unsure, answer on both views
                 instead of ignoring these images. Uses no vote of any unlabelled image (LEAKAGE RULE).
  VoteMatch = FixMatch+ (D57) + `targets: soft` (labelled targets = the labelled images' vote share) + this term.

LEAKAGE RULE: labels and votes come from ctx.data.labelled only. Pool images are read as images (paths), and their
pseudo-labels are the model's own predictions.
"""
import time

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image
from torch.utils.data import DataLoader, Dataset
from torchvision.transforms import v2

from . import stages
from .data.base import IMAGENET_MEAN, IMAGENET_STD, Rot90, Rot180, build_transforms
from .losses import soft_cross_entropy
from .models import HSRLNet


def build_model(cfg, data):
    return HSRLNet(n_classes=data.n_classes, **cfg["model"])


def strong_transform(aug, fm):
    """Weak training transform (flips, rotation, colour jitter) + RandAugment, then random erasing (FixMatch's strong
    augmentation: RandAugment + Cutout)."""
    t = [v2.ToImage()]
    if aug.get("resize"):
        t.append(v2.Resize(aug["resize"], antialias=True))
    t += [v2.RandomHorizontalFlip(aug["hflip"]), v2.RandomVerticalFlip(aug["vflip"])]
    if aug["rotation"] == "rot180":
        t.append(Rot180(aug.get("rotation_p", 0.5)))
    elif aug["rotation"] == "rot90":
        t.append(Rot90())
    if aug.get("color_jitter"):
        t.append(v2.ColorJitter(**aug["color_jitter"]))
    t += [v2.RandAugment(num_ops=fm["randaugment_ops"], magnitude=fm["randaugment_magnitude"]),
          v2.ToDtype(torch.float32, scale=True), v2.Normalize(IMAGENET_MEAN, IMAGENET_STD),
          v2.RandomErasing(p=fm["erase_p"], scale=tuple(fm["erase_scale"]), value=0)]
    return v2.Compose(t)


class TwoViewDataset(Dataset):
    """Pool images (paths only) as {'idx', 'weak', 'strong'}."""

    def __init__(self, df, image_root, weak, strong):
        from pathlib import Path
        self.paths = [str(Path(image_root) / p) for p in df["path"]]
        self.weak, self.strong = weak, strong

    def __len__(self):
        return len(self.paths)

    def __getitem__(self, i):
        with Image.open(self.paths[i]) as im:
            im = im.convert("RGB")
            return {"idx": i, "weak": self.weak(im), "strong": self.strong(im)}


def fixmatch_loss(logits_l, soft_l, logits_s, probs_w, tau, lambda_u):
    """Returns (loss, labelled CE, unlabelled CE, mask). probs_w: weak-view probabilities (no gradient)."""
    conf, pseudo = probs_w.max(1)
    mask = (conf >= tau).float()
    loss_l = soft_cross_entropy(logits_l, soft_l)
    loss_u = (F.cross_entropy(logits_s.float(), pseudo, reduction="none") * mask).mean()
    return loss_l + lambda_u * loss_u, loss_l, loss_u, mask


def uncertain_consistency(logits_s, probs_w, mask):
    """D59: mean over the unlabelled batch of [not confident] * KL(probs_w || softmax(logits_s)). probs_w carries no
    gradient; confident images (mask = 1) are left to FixMatch's pseudo-label loss."""
    p = probs_w.clamp_min(1e-8)
    kl = (p * (p.log() - F.log_softmax(logits_s.float(), 1))).sum(1)
    return (kl * (1.0 - mask)).mean()


def _cycle(dl):
    while True:
        for b in dl:
            yield b


def release_loaders(generators, loaders):
    """Shut down the training DataLoader worker processes once training is over (engineering only, 2026-11-27).
    On Windows each worker imports torch and commits about 2 GB; with the 6 training workers still alive, the 4 new
    evaluation workers exceeded the commit limit (error 1455) in f0s0_fm_ema. Evaluation uses its own loader and
    deterministic transforms, so its predictions do not depend on this."""
    import gc
    for g in generators:
        g.close()
    for dl in loaders:
        it = getattr(dl, "_iterator", None)       # persistent_workers keeps the iterator (and workers) on the loader
        if it is not None and hasattr(it, "_shutdown_workers"):
            it._shutdown_workers()
        dl._iterator = None
    gc.collect()


def cosine_factor(step, total):
    """FixMatch's learning-rate multiplier at step `step` of `total` (D57 option schedule=cosine)."""
    return float(np.cos(7 * np.pi * step / (16 * total)))


class EMA:
    """Exponential moving average of a model's parameters; buffers (BatchNorm statistics) are copied (D57)."""

    def __init__(self, model, decay):
        import copy
        self.decay, self.model = decay, copy.deepcopy(model).eval()
        for p in self.model.parameters():
            p.requires_grad_(False)

    @torch.no_grad()
    def update(self, model):
        for e, p in zip(self.model.parameters(), model.parameters()):
            e.mul_(self.decay).add_(p.detach(), alpha=1 - self.decay)
        for e, b in zip(self.model.buffers(), model.buffers()):
            e.copy_(b)


class DistAlign:
    """ReMixMatch distribution alignment (D57): p <- normalise(p * prior / mean of recent p). `prior` comes from the
    labelled images only."""

    def __init__(self, prior, window):
        self.prior, self.window, self.hist = torch.as_tensor(prior, dtype=torch.float32), window, []

    def __call__(self, probs):
        self.hist = (self.hist + [probs.mean(0)])[-self.window:]
        avg = torch.stack(self.hist).mean(0)
        p = probs * (self.prior.to(probs.device) / avg.clamp_min(1e-6))
        return p / p.sum(1, keepdim=True)


def labelled_prior(lab, n_classes):
    """Class prior from the labelled table only: the mean vote share (binary) or the label frequencies."""
    mode = "soft" if n_classes == 2 and "q" in lab else "hard"
    return stages.hard_or_soft_targets(lab, mode, n_classes).mean(0)


def run(ctx, model, metrics, hook, evaluate_stage):
    c, K = ctx.cfg["fixmatch"], ctx.data.n_classes
    lab = ctx.data.labelled
    stages.set_trainable(model, f=True, g=False, h=True)
    tgt = stages.hard_or_soft_targets(lab, c.get("targets", "hard"), K)
    dl_l = stages.make_loader(ctx, lab, train=True, batch_size=c["batch_size"], targets=lab.label.clip(lower=0),
                              soft=tgt, shuffle=True, stream=30)
    g = torch.Generator()
    g.manual_seed(ctx.seed * 1000 + 31)
    nw = ctx.cfg["data"].get("num_workers", 4)
    ds_u = TwoViewDataset(ctx.data.unlabelled, ctx.data.image_root, build_transforms(ctx.cfg["augment"], True),
                          strong_transform(ctx.cfg["augment"], c))
    dl_u = DataLoader(ds_u, batch_size=c["mu"] * c["batch_size"], shuffle=True, drop_last=True, generator=g,
                      num_workers=nw, pin_memory=ctx.device.type == "cuda", worker_init_fn=stages._seed_worker,
                      persistent_workers=nw > 0)
    opt = torch.optim.AdamW(list(model.f.parameters()) + list(model.h.parameters()), lr=c["lr"],
                            weight_decay=c["weight_decay"])
    # D57 options, all off by default (then nothing below is created and the D53 code path is unchanged)
    schedule = c.get("schedule", "constant")
    if schedule not in ("constant", "cosine"):
        raise ValueError(f"fixmatch.schedule={schedule}")
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda k: cosine_factor(k, c["steps"])) if schedule == "cosine" else None
    ema = EMA(model, c["ema_decay"]) if c.get("ema_decay", 0) > 0 else None
    da = DistAlign(labelled_prior(lab, K), c.get("dist_align_window", 32)) if c.get("dist_align", False) else None
    w_a = float(c.get("uncertain_weight", 0.0))        # D59, off by default
    it_l, it_u = _cycle(dl_l), _cycle(dl_u)
    history, acc, t0 = [], {"loss": [], "loss_l": [], "loss_u": [], "mask": [], "pseudo1": []}, time.time()
    for step in range(c["steps"]):
        b, u = next(it_l), next(it_u)
        model.train()
        with torch.no_grad(), ctx.autocast():
            probs_w = F.softmax(model(u["weak"].to(ctx.device, non_blocking=True)).float(), 1)
            if da is not None:
                probs_w = da(probs_w)
        x = torch.cat([b["image"], u["strong"]]).to(ctx.device, non_blocking=True)
        with ctx.autocast():
            logits = model(x)
        n_l = len(b["image"])
        loss, loss_l, loss_u, mask = fixmatch_loss(logits[:n_l], b["soft"].to(ctx.device), logits[n_l:], probs_w,
                                                   c["tau"], c["lambda_u"])
        if w_a > 0:     # D59 VoteMatch: keep the unsure unlabelled images, consistently unsure
            loss_a = uncertain_consistency(logits[n_l:], probs_w, mask)
            loss = loss + w_a * loss_a
            acc.setdefault("loss_a", []).append(loss_a.item())
        opt.zero_grad(set_to_none=True)
        loss.backward()
        opt.step()
        if sched is not None:
            sched.step()
        if ema is not None:
            ema.update(model)
        for k, v in (("loss", loss), ("loss_l", loss_l), ("loss_u", loss_u), ("mask", mask.mean())):
            acc[k].append(v.item())
        acc["pseudo1"].append(((probs_w.argmax(1) == 1).float() * mask).sum().item() / max(1.0, mask.sum().item()))
        ctx.write_log(stage="fixmatch", epoch=step // c["log_every"], step=ctx.global_step, loss=loss.item(),
                      lr=c["lr"] if sched is None else opt.param_groups[0]["lr"])
        ctx.global_step += 1
        ctx.thermal.step("fixmatch")
        if (step + 1) % c["log_every"] == 0 or step + 1 == c["steps"]:
            row = {"step": step + 1, **{k: float(np.mean(v)) for k, v in acc.items()}, "sec": time.time() - t0}
            history.append(row)
            print(f"[fixmatch] step {step + 1}/{c['steps']} loss {row['loss']:.4f} (lab {row['loss_l']:.4f}, "
                  f"unl {row['loss_u']:.4f}) mask {row['mask']:.3f} ({row['sec']:.0f}s)", flush=True)
            acc, t0 = {k: [] for k in acc}, time.time()
    metrics["fixmatch"] = history
    release_loaders([it_l, it_u], [dl_l, dl_u])     # training is over: free its worker processes before evaluation
    if ema is not None:     # D57: evaluate the averaged weights (FixMatch's evaluation model)
        model.load_state_dict(ema.model.state_dict())
        metrics["fixmatch_eval_model"] = f"ema (decay {c['ema_decay']})"
    evaluate_stage(ctx, model, "fixmatch", metrics)
