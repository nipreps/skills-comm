#!/usr/bin/env python3
"""Small standard-library PNG writer and PPM converter for pod-safe QC images."""
from __future__ import annotations

import argparse
import binascii
from pathlib import Path
import struct
import zlib


FONT = {
    "A": ("010", "101", "111", "101", "101"), "B": ("110", "101", "110", "101", "110"),
    "C": ("011", "100", "100", "100", "011"), "D": ("110", "101", "101", "101", "110"),
    "E": ("111", "100", "110", "100", "111"), "F": ("111", "100", "110", "100", "100"),
    "G": ("011", "100", "101", "101", "011"), "H": ("101", "101", "111", "101", "101"),
    "I": ("111", "010", "010", "010", "111"), "J": ("001", "001", "001", "101", "010"),
    "K": ("101", "101", "110", "101", "101"), "L": ("100", "100", "100", "100", "111"),
    "M": ("101", "111", "111", "101", "101"), "N": ("101", "111", "111", "111", "101"),
    "O": ("010", "101", "101", "101", "010"), "P": ("110", "101", "110", "100", "100"),
    "Q": ("010", "101", "101", "011", "001"), "R": ("110", "101", "110", "101", "101"),
    "S": ("011", "100", "010", "001", "110"), "T": ("111", "010", "010", "010", "010"),
    "U": ("101", "101", "101", "101", "111"), "V": ("101", "101", "101", "101", "010"),
    "W": ("101", "101", "111", "111", "101"), "X": ("101", "101", "010", "101", "101"),
    "Y": ("101", "101", "010", "010", "010"), "Z": ("111", "001", "010", "100", "111"),
    "0": ("111", "101", "101", "101", "111"), "1": ("010", "110", "010", "010", "111"),
    "2": ("110", "001", "010", "100", "111"), "3": ("110", "001", "010", "001", "110"),
    "4": ("101", "101", "111", "001", "001"), "5": ("111", "100", "110", "001", "110"),
    "6": ("011", "100", "110", "101", "010"), "7": ("111", "001", "010", "010", "010"),
    "8": ("010", "101", "010", "101", "010"), "9": ("010", "101", "011", "001", "110"),
    "-": ("000", "000", "111", "000", "000"), ".": ("000", "000", "000", "000", "010"),
}


def write_png(path: str | Path, rgb) -> None:
    """Write an HxWx3 uint8 array as a valid RGB PNG using only the stdlib."""
    height, width, channels = rgb.shape
    if height < 1 or width < 1 or channels != 3:
        raise ValueError(f"expected nonempty HxWx3 RGB image, got {rgb.shape}")
    if str(rgb.dtype) != "uint8":
        raise ValueError("RGB image must have uint8 dtype")
    raw = rgb.tobytes(order="C")
    stride = width * 3
    scanlines = b"".join(b"\x00" + raw[y * stride:(y + 1) * stride] for y in range(height))

    def chunk(tag: bytes, payload: bytes) -> bytes:
        body = tag + payload
        return struct.pack(">I", len(payload)) + body + struct.pack(">I", binascii.crc32(body) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(scanlines, level=6))
           + chunk(b"IEND", b""))
    Path(path).write_bytes(png)
    validate_png(path)


def validate_png(path: str | Path) -> tuple[int, int]:
    data = Path(path).read_bytes()
    if len(data) < 33 or data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
        raise ValueError(f"not a valid PNG: {path}")
    width, height = struct.unpack(">II", data[16:24])
    if width == 0 or height == 0:
        raise ValueError(f"PNG has empty dimensions: {path}")
    return width, height


def _ppm_tokens(data: bytes, count: int):
    pos = 0
    tokens = []
    for _ in range(count):
        while pos < len(data):
            if data[pos] in b" \t\r\n\f\v":
                pos += 1
            elif data[pos] == ord("#"):
                end = data.find(b"\n", pos)
                pos = len(data) if end < 0 else end + 1
            else:
                break
        start = pos
        while pos < len(data) and data[pos] not in b" \t\r\n\f\v#":
            pos += 1
        if start == pos:
            raise ValueError("truncated PPM header")
        tokens.append(data[start:pos])
    return tokens, pos


def ppm_to_rgb(path: str | Path):
    """Read P3 or 8-bit P6 PPM into uint8 RGB without Pillow."""
    import numpy as np

    data = Path(path).read_bytes()
    head, pos = _ppm_tokens(data, 4)
    magic, w_b, h_b, max_b = head
    if magic not in (b"P3", b"P6"):
        raise ValueError(f"expected P3/P6 PPM, got {magic!r}")
    width, height, maximum = int(w_b), int(h_b), int(max_b)
    if width < 1 or height < 1 or maximum < 1 or maximum > 255:
        raise ValueError("unsupported PPM dimensions or max value (expected 8-bit PPM)")
    if magic == b"P6":
        if pos >= len(data) or data[pos] not in b" \t\r\n\f\v":
            raise ValueError("PPM header missing pixel-data separator")
        if data[pos:pos + 2] == b"\r\n":
            pos += 2
        else:
            pos += 1
        pixels = data[pos:]
        expected = width * height * 3
        if len(pixels) != expected:
            raise ValueError(f"PPM payload has {len(pixels)} bytes; expected {expected}")
        rgb = np.frombuffer(pixels, dtype=np.uint8).reshape(height, width, 3).copy()
    else:
        values, _ = _ppm_tokens(data[pos:], width * height * 3)
        rgb = np.asarray([int(v) for v in values], dtype=np.uint16).reshape(height, width, 3)
    if maximum != 255:
        rgb = ((rgb.astype(np.uint16) * 255 + maximum // 2) // maximum).astype(np.uint8)
    return rgb.astype(np.uint8, copy=False)


def resize_nearest(image, out_h: int, out_w: int):
    import numpy as np

    ys = np.linspace(0, image.shape[0] - 1, out_h).astype(int)
    xs = np.linspace(0, image.shape[1] - 1, out_w).astype(int)
    return image[ys[:, None], xs[None, :]]


def draw_text(image, x: int, y: int, text: str, color=(255, 255, 255), scale: int = 2):
    for char in text.upper():
        glyph = FONT.get(char)
        if glyph:
            for gy, row in enumerate(glyph):
                for gx, bit in enumerate(row):
                    if bit == "1":
                        image[y + gy * scale:y + (gy + 1) * scale,
                              x + gx * scale:x + (gx + 1) * scale] = color
        x += (4 if char != " " else 3) * scale


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("ppm-to-png", "validate"))
    parser.add_argument("source")
    parser.add_argument("destination", nargs="?")
    args = parser.parse_args()
    if args.command == "validate":
        w, h = validate_png(args.source)
        print(f"valid PNG: {w}x{h}")
        return
    if not args.destination:
        parser.error("ppm-to-png requires a destination")
    write_png(args.destination, ppm_to_rgb(args.source))
    w, h = validate_png(args.destination)
    print(f"wrote PNG: {w}x{h}")


if __name__ == "__main__":
    main()
