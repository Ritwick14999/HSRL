"""Image assets for the final presentation (D60; no training). Writes to docs/figures/ (gitignored: these are
pictures of dataset images, which are not ours to redistribute).

  gleason_<core>_image.png      the core, downscaled
  gleason_<core>_map<k>.png     pathologist k's annotation map, flat colours (nearest-neighbour downscale)
  gleason_<core>_shares.csv     each pathologist's share of G3 / G4 / G5 / benign among annotated pixels
  mhist_<group>.png             the MHIST example images chosen by analysis/flagging_check.py (examples.csv)
  tsne_projection_row.png       bottom row of results/REPORT_figures/tsne_f0s0_q.png (projection z) with its colour bar

Core choice (fixed rule): among the 36 cores annotated by all six pathologists, the one with the most kept 512 px
patches whose votes are split (labels_benign-drop). Mask values (ASSUMPTIONS D1, D2): 0 = not annotated, 1 and 6 =
benign, 3 / 4 / 5 = Gleason grade.

Usage: python -I analysis/presentation_figures.py
"""
import io
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "figures"
G = ROOT / "data" / "gleason"
# validated with the dataviz validator (--ordinal): G3 -> G5 light to dark, one hue; benign neutral; none white
COLOURS = {0: (255, 255, 255), 1: (211, 208, 216), 6: (211, 208, 216), 3: (0xB9, 0xA6, 0xDC), 4: (0x7B, 0x5B, 0xB5),
           5: (0x3B, 0x2A, 0x5C)}


def pick_core():
    cr = pd.read_csv(ROOT / "data" / "processed" / "gleason" / "core_readers.csv")
    six = cr[(cr[[f"r{k}" for k in range(1, 7)]] == "annotated").all(axis=1)].core_id
    p = pd.read_csv(ROOT / "data" / "processed" / "gleason" / "p512" / "labels_benign-drop" / "patches.csv")
    p = p[p.core_id.isin(six) & ~p.unanimous]
    counts = p.groupby("core_id").size().sort_values(ascending=False, kind="stable")
    return counts.index[0], int(counts.iloc[0]), len(six)


def main():
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    core, n_split, n_six = pick_core()
    print(f"core {core}: {n_split} split-vote patches (most of the {n_six} six-reader cores)")
    img = Image.open(G / "TrainImgs" / f"{core}.jpg").convert("RGB")
    w, h = img.size
    img.resize((900, round(900 * h / w)), Image.LANCZOS).save(OUT / f"gleason_{core}_image.png")
    shares = []
    for k in range(1, 7):
        m = np.array(Image.open(G / f"Map{k}" / f"{core}_classimg_nonconvex.png"))
        assert m.shape == (h, w), (k, m.shape, (h, w))
        unknown = set(np.unique(m).tolist()) - set(COLOURS)
        assert not unknown, f"Map{k}: unexpected mask values {unknown}"
        small = np.array(Image.fromarray(m).resize((450, round(450 * h / w)), Image.NEAREST))
        rgb = np.zeros(small.shape + (3,), dtype=np.uint8)
        for v, c in COLOURS.items():
            rgb[small == v] = c
        Image.fromarray(rgb).save(OUT / f"gleason_{core}_map{k}.png")
        ann = m[m > 0]
        shares.append(dict(pathologist=k, annotated_share=float((m > 0).mean()),
                           benign=float(np.isin(ann, [1, 6]).mean()), g3=float((ann == 3).mean()),
                           g4=float((ann == 4).mean()), g5=float((ann == 5).mean())))
    sh = pd.DataFrame(shares)
    sh.to_csv(OUT / f"gleason_{core}_shares.csv", index=False, float_format="%.4f")
    print(sh.round(3).to_string(index=False))

    ex = pd.read_csv(ROOT / "results" / "flagging_summary" / "examples.csv")
    for r in ex.itertuples():
        name = {"7-0 HP": "hp70", "7-0 SSA": "ssa70", "4-3 split": "split43"}[r.group]
        src = ROOT / "data" / "mhist" / "images" / f"{r.patch_id}.png"
        shutil.copyfile(src, OUT / f"mhist_{name}.png")
        print(name, r.patch_id, Image.open(src).size)

    t = Image.open(ROOT / "results" / "REPORT_figures" / "tsne_f0s0_q.png").convert("RGB")
    tw, th = t.size
    t.crop((0, int(0.465 * th), tw, th)).save(OUT / "tsne_projection_row.png")
    print("t-SNE crop from", t.size)


if __name__ == "__main__":
    main()
