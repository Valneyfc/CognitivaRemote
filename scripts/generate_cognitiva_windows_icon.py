#!/usr/bin/env python3
"""Generate the Cognitiva Remote Windows icon using only Python's standard library.

This produces a multi-resolution PNG-backed .ico file. It does not change the
RustDesk library, service identifiers, authentication or connection protocol.
"""
from __future__ import annotations

import argparse
import math
from pathlib import Path
import struct
import zlib


def distance_to_segment(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def pixel(x, y):
    # All geometry is defined on a virtual 128x128 canvas.
    radius = 26.0
    cx = max(radius, min(128.0 - radius, x))
    cy = max(radius, min(128.0 - radius, y))
    if math.hypot(x - cx, y - cy) > radius:
        return (0, 0, 0, 0)

    t = min(1.0, max(0.0, (x + y) / 256.0))
    base = (
        round(50 * (1 - t) + 18 * t),
        round(140 * (1 - t) + 52 * t),
        round(229 * (1 - t) + 91 * t),
        255,
    )
    # Desktop screen outline and base.
    if (20 <= x <= 108 and 25 <= y <= 87 and
        (min(x - 20, 108 - x, y - 25, 87 - y) <= 5)):
        return (255, 255, 255, 255)
    if (distance_to_segment(x, y, 64, 87, 64, 100) <= 3.5 or
        distance_to_segment(x, y, 43, 101, 85, 101) <= 3.5):
        return (255, 255, 255, 255)
    # Up arrow signifies a deliberate, user-visible remote interaction.
    if any(distance_to_segment(x, y, *line) <= 3.5 for line in (
        (50, 56, 64, 42), (64, 42, 78, 56), (64, 42, 64, 72)
    )):
        return (133, 191, 255, 255)
    return base


def png_chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data +
            struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff))


def render_png(size):
    rows = bytearray()
    for y in range(size):
        rows.append(0)  # PNG filter: none
        for x in range(size):
            rows.extend(pixel((x + 0.5) * 128 / size, (y + 0.5) * 128 / size))
    header = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    return (b"\\x89PNG\\r\\n\\x1a\\n" + png_chunk(b"IHDR", header) +
            png_chunk(b"IDAT", zlib.compress(bytes(rows), level=9)) +
            png_chunk(b"IEND", b""))


def build_icon():
    images = [(size, render_png(size)) for size in (16, 32, 48, 256)]
    offset = 6 + len(images) * 16
    entries = []
    for size, data in images:
        entries.append(struct.pack(
            "<BBBBHHII", size if size < 256 else 0,
            size if size < 256 else 0, 0, 0, 1, 32, len(data), offset
        ))
        offset += len(data)
    return struct.pack("<HHH", 0, 1, len(images)) + b"".join(entries) + b"".join(
        data for _, data in images
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(build_icon())
    print(f"Generated Cognitiva Remote icon: {args.output}")


if __name__ == "__main__":
    main()
