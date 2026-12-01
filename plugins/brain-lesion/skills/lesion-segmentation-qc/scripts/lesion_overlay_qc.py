#!/usr/bin/env python3
"""
Lesion QC overlay: 3-plane mosaic, slices chosen where the lesion actually is.

Sampling slices across the whole volume is how a small lesion passes review --
most panels show lesion-free brain and the eye reads the montage as clean. This
picks the slices carrying the most lesion in each plane instead, so every panel
is informative, and it draws both a translucent fill and a bright contour so
that both extent and boundary placement are visible at once.

Usage: lesion_overlay_qc.py <anat.nii.gz> <lesion.nii.gz> <out.png> [--slices 9]

Requires: numpy and nibabel. PNG encoding uses the Python standard library.
"""
import argparse
import os
from pathlib import Path
import tempfile

import numpy as np
import nibabel as nib
import raster_png


def load_ras(p):
    img = nib.as_closest_canonical(nib.load(p))
    return np.asanyarray(img.dataobj, dtype=np.float32), np.asarray(img.header.get_zooms()[:3])


def clip(v, lo=1, hi=99):
    if not v.any():
        return v
    a, b = np.percentile(v[v > 0], [lo, hi])
    return np.clip((v - a) / (b - a + 1e-6), 0, 1)


def take(vol, axis, i):
    s = [slice(None)] * 3
    s[axis] = i
    return vol[tuple(s)]


def make_panel(anat_slice, lesion_slice, title, tile_w=168, tile_h=150):
    gray = np.clip(anat_slice * 255, 0, 255).astype(np.uint8)
    rgb = np.repeat(gray[:, :, None], 3, axis=2)
    m = lesion_slice > 0.5
    orange = np.array([255, 80, 0], dtype=np.float32)
    rgb[m] = (rgb[m].astype(np.float32) * 0.55 + orange * 0.45).astype(np.uint8)
    inside = m.copy()
    inside[1:, :] &= m[:-1, :]
    inside[:-1, :] &= m[1:, :]
    inside[:, 1:] &= m[:, :-1]
    inside[:, :-1] &= m[:, 1:]
    rgb[m & ~inside] = (0, 255, 255)
    fit_h = tile_h - 18
    scale = min(tile_w / rgb.shape[1], fit_h / rgb.shape[0])
    out_w = max(1, int(round(rgb.shape[1] * scale)))
    out_h = max(1, int(round(rgb.shape[0] * scale)))
    resized = raster_png.resize_nearest(rgb, out_h, out_w)
    panel = np.zeros((tile_h, tile_w, 3), dtype=np.uint8)
    raster_png.draw_text(panel, 4, 4, title[:18], scale=2)
    y = 18 + (fit_h - out_h) // 2
    x = (tile_w - out_w) // 2
    panel[y:y + out_h, x:x + out_w] = resized
    return panel


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("anat"); ap.add_argument("lesion"); ap.add_argument("out")
    ap.add_argument("--slices", type=int, default=9)
    args = ap.parse_args()

    anat, zooms = load_ras(args.anat)
    les, _ = load_ras(args.lesion)
    if anat.shape != les.shape:
        raise SystemExit(f"ERROR: anat {anat.shape} != lesion {les.shape}")

    m = (les > 0.5).astype(np.float32)
    vol = float(m.sum()) * float(np.prod(zooms)) / 1000.0
    if m.sum() == 0:
        raise SystemExit("ERROR: lesion mask is empty -- nothing to display")

    a = clip(anat)
    n = args.slices
    tile_w, tile_h, gap, header_h = 168, 150, 3, 62
    canvas_w = n * tile_w + (n - 1) * gap
    canvas = np.zeros((header_h + 3 * tile_h + 2 * gap, canvas_w, 3), dtype=np.uint8)
    header = np.zeros((header_h, canvas_w, 3), dtype=np.uint8)
    basename = Path(args.lesion).name.upper()
    basename = "".join(char if char in raster_png.FONT or char == " " else "-" for char in basename)
    max_chars = max(1, (canvas_w - 10) // 8)
    raster_png.draw_text(header, 5, 3, f"VOL {vol:.2f} CM3"[:max_chars], scale=2)
    raster_png.draw_text(header, 5, 21, "TOP LESION SLICES"[:max_chars], scale=2)
    raster_png.draw_text(header, 5, 39, basename[:max_chars], scale=2)
    canvas[:header_h] = header
    row_indices = []
    for row, (axis, label) in enumerate([(2, "AXIAL"), (1, "CORONAL"), (0, "SAGITTAL")]):
        # rank slices by how much lesion they carry, then show them in
        # anatomical order so the montage still reads as a sweep
        per = m.sum(axis=tuple(i for i in range(3) if i != axis))
        idx = np.sort(np.argsort(per)[::-1][:n])
        row_indices.append([int(i) for i in idx])
        for col, i in enumerate(idx):
            a_sl, m_sl = np.rot90(take(a, axis, int(i))), np.rot90(take(m, axis, int(i)))
            panel = make_panel(a_sl, m_sl, f"{label if col == 0 else ''} {int(i)}")
            y0, x0 = header_h + row * (tile_h + gap), col * (tile_w + gap)
            canvas[y0:y0 + tile_h, x0:x0 + tile_w] = panel
    output = Path(args.out)
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise SystemExit(f"ERROR: refusing to overwrite existing QC overlay: {output}")
    handle = tempfile.NamedTemporaryFile(
        prefix=f".{output.stem}.", suffix=".png", dir=output.parent, delete=False
    )
    temporary = Path(handle.name)
    handle.close()
    try:
        raster_png.write_png(temporary, canvas)
        os.replace(temporary, output)
    finally:
        temporary.unlink(missing_ok=True)
    print(f"Lesion QC overlay saved: {output}  ({vol:.2f} cm3)")
    print(f"Panel rows are axial, coronal, sagittal; sampled indices: {row_indices}")


if __name__ == "__main__":
    main()
