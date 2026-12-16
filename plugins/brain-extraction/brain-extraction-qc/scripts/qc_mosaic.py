#!/usr/bin/env python3
"""
Brain extraction QC mosaic: 3 planes x N slices, mask filled plus edge contour.

This is the human-facing companion to qc_metrics.py. It answers "show me" where
the metrics answer "how much". Slices are sampled across the mask bounding box
rather than the whole field of view, so panels are not wasted on empty air.

Usage:
    python qc_mosaic.py <anat.nii.gz> <mask.nii.gz> <out.png> [--slices 13]

Requires: numpy and nibabel. PNG encoding uses the Python standard library.
"""
import argparse
import os
from pathlib import Path
import tempfile

import numpy as np
import nibabel as nib
import raster_png


def load_ras(path):
    img = nib.as_closest_canonical(nib.load(path))
    return np.asanyarray(img.dataobj, dtype=np.float32), np.asarray(img.header.get_zooms()[:3])


def percentile_clip(vol, lo=1, hi=99):
    if not vol.any():
        return vol
    lo_v, hi_v = np.percentile(vol[vol > 0], [lo, hi])
    return np.clip((vol - lo_v) / (hi_v - lo_v + 1e-6), 0, 1)


def slice_indices(mask_bin, axis, n):
    """Sample n slices spanning the mask extent along `axis`, plus a margin."""
    shape = mask_bin.shape[axis]
    if np.any(mask_bin):
        coords = np.argwhere(mask_bin)
        lo, hi = int(coords[:, axis].min()), int(coords[:, axis].max())
        pad = max(2, int(round((hi - lo + 1) * 0.08)))
        start, stop = max(0, lo - pad), min(shape - 1, hi + pad)
    else:
        start, stop = int(shape * 0.05), int(shape * 0.95)
    return np.unique(np.linspace(start, stop, n, dtype=int))


def take(vol, axis, i):
    sl = [slice(None)] * 3
    sl[axis] = i
    return vol[tuple(sl)]


def make_panel(anat_slice, mask_slice, title, tile_w=168, tile_h=150):
    gray = np.clip(anat_slice * 255, 0, 255).astype(np.uint8)
    rgb = np.repeat(gray[:, :, None], 3, axis=2)
    m = mask_slice > 0.5
    red = np.array([255, 40, 20], dtype=np.float32)
    rgb[m] = (rgb[m].astype(np.float32) * 0.70 + red * 0.30).astype(np.uint8)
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
    ap.add_argument("anat"); ap.add_argument("mask"); ap.add_argument("out")
    ap.add_argument("--slices", type=int, default=13)
    args = ap.parse_args()

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    anat, zooms = load_ras(args.anat)
    mask, _ = load_ras(args.mask)
    if anat.shape != mask.shape:
        raise SystemExit(f"ERROR: anat shape {anat.shape} != mask shape {mask.shape}")

    mask_bin = (mask > 0.5).astype(np.float32)
    anat_n = percentile_clip(anat)
    n = args.slices
    vol_cm3 = float(mask_bin.sum()) * float(np.prod(zooms)) / 1000.0

    tile_w, tile_h, gap, header_h = 168, 150, 3, 26
    canvas_w = n * tile_w + (n - 1) * gap
    canvas = np.zeros((header_h + 3 * tile_h + 2 * gap, canvas_w, 3), dtype=np.uint8)
    header = np.zeros((header_h, canvas_w, 3), dtype=np.uint8)
    basename = Path(args.mask).name.upper()
    basename = "".join(char if char in raster_png.FONT or char == " " else "-" for char in basename)
    header_text = f"MASK VOL {vol_cm3:.1f} CM3 {basename}"
    max_chars = max(1, (canvas_w - 10) // 8)
    raster_png.draw_text(header, 5, 7, header_text[:max_chars], scale=2)
    canvas[:header_h] = header
    row_indices = []
    # RAS axes: 2 = axial, 1 = coronal, 0 = sagittal.
    for row, (axis, label) in enumerate([(2, "AXIAL"), (1, "CORONAL"), (0, "SAGITTAL")]):
        idx = slice_indices(mask_bin, axis, n)
        row_indices.append([int(i) for i in idx])
        for col, i in enumerate(idx):
            a_sl, m_sl = np.rot90(take(anat_n, axis, i)), np.rot90(take(mask_bin, axis, i))
            panel = make_panel(a_sl, m_sl, f"{label if col == 0 else ''} {int(i)}")
            y0, x0 = header_h + row * (tile_h + gap), col * (tile_w + gap)
            canvas[y0:y0 + tile_h, x0:x0 + tile_w] = panel
    output = Path(args.out)
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise SystemExit(f"ERROR: refusing to overwrite existing QC mosaic: {output}")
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
    print(f"QC mosaic saved: {output}  (mask volume {vol_cm3:.1f} cm3)")
    print(f"Panel rows are axial, coronal, sagittal; sampled indices: {row_indices}")


if __name__ == "__main__":
    main()
