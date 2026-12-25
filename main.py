#!/usr/bin/env python3
"""Shh — He's Knocking! — make.fun picture contest entry.

Validates the shipped picture (entry.jpg: a complete JPEG within the
1 MiB cap) and writes it byte-for-byte to /output/entry.png so every
run is deterministic. Stdlib only, no network.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "entry.jpg")
DST = "/output/entry.png"
CAP = 1024 * 1024  # 1 MiB


def fail(msg):
    print(f"error: {msg}", file=sys.stderr)
    return 1


def check_jpeg(data):
    """Return None if data is one complete JPEG, else a reason string."""
    if len(data) < 4:
        return "file too small to be a JPEG"
    if data[:2] != b"\xff\xd8":
        return "missing JPEG SOI marker"
    if data[-2:] != b"\xff\xd9":
        return "missing JPEG EOI marker (truncated?)"
    # Walk marker segments until SOS; entropy data after SOS is opaque.
    i = 2
    seen_frame = False
    while i < len(data) - 1:
        if data[i] != 0xFF:
            return f"expected marker at offset {i}"
        marker = data[i + 1]
        if marker == 0xD9:  # EOI before any scan
            break
        if marker == 0xDA:  # SOS: scan data runs to the final EOI
            if not seen_frame:
                return "scan data before any frame header"
            return None
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            seen_frame = True
            # SOF payload: precision(1) height(2) width(2) after length.
            if i + 9 <= len(data):
                height = (data[i + 5] << 8) | data[i + 6]
                width = (data[i + 7] << 8) | data[i + 8]
                if (width, height) != (1024, 1024):
                    return f"expected 1024x1024, got {width}x{height}"
        if i + 4 > len(data):
            return "truncated segment header"
        seg_len = (data[i + 2] << 8) | data[i + 3]
        if seg_len < 2 or i + 2 + seg_len > len(data):
            return "segment length out of bounds"
        i += 2 + seg_len
    return "no scan data found"


def main():
    try:
        with open(SRC, "rb") as fh:
            data = fh.read()
    except OSError as exc:
        return fail(f"cannot read entry.jpg: {exc}")
    if not data:
        return fail("entry.jpg is empty")
    if len(data) > CAP:
        return fail(f"entry.jpg is {len(data)} bytes, over the 1 MiB cap")
    problem = check_jpeg(data)
    if problem:
        return fail(f"entry.jpg is not a valid JPEG: {problem}")
    os.makedirs(os.path.dirname(DST), exist_ok=True)
    tmp = DST + ".tmp"
    with open(tmp, "wb") as fh:
        fh.write(data)
    os.replace(tmp, DST)  # atomic publish
    print(f"wrote {DST} ({len(data)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
