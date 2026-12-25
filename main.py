#!/usr/bin/env python3
"""Shh - He's Knocking! entry runner.

The picture ships beside this file as entry.jpg. Running the script
checks that the picture is one whole 1024x1024 JPEG under the size
cap, then copies it unchanged to /output/entry.png. The copy is
byte-for-byte, so repeated runs always produce the same output.
Only the standard library is used and nothing touches the network.
"""

import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
PICTURE = os.path.join(ROOT, "entry.jpg")
TARGET = "/output/entry.png"
MAX_BYTES = 1024 * 1024
WANTED = (1024, 1024)


def die(reason):
    sys.stderr.write("entry rejected: " + reason + "\n")
    return 1


def scan_jpeg(blob):
    """Walk the JPEG marker segments; return a problem or None."""
    if len(blob) < 4:
        return "too short to be a JPEG"
    if blob[0:2] != b"\xff\xd8":
        return "start-of-image marker missing"
    if blob[-2:] != b"\xff\xd9":
        return "end-of-image marker missing, file looks cut off"
    pos = 2
    frame_seen = False
    while pos + 1 < len(blob):
        if blob[pos] != 0xFF:
            return "marker expected at byte %d" % pos
        kind = blob[pos + 1]
        if kind == 0xD9:
            break
        if kind == 0xDA:
            if not frame_seen:
                return "scan data arrived before any frame header"
            return None
        if 0xC0 <= kind <= 0xCF and kind not in (0xC4, 0xC8, 0xCC):
            frame_seen = True
            if pos + 9 <= len(blob):
                height = (blob[pos + 5] << 8) | blob[pos + 6]
                width = (blob[pos + 7] << 8) | blob[pos + 8]
                if (width, height) != WANTED:
                    return "picture is %dx%d, wanted %dx%d" % (
                        width, height, WANTED[0], WANTED[1])
        if pos + 4 > len(blob):
            return "segment header is cut off"
        seg = (blob[pos + 2] << 8) | blob[pos + 3]
        if seg < 2 or pos + 2 + seg > len(blob):
            return "segment length runs past the end of the file"
        pos += 2 + seg
    return "no scan data anywhere in the file"


def load_picture():
    with open(PICTURE, "rb") as handle:
        return handle.read()


def publish(blob):
    folder = os.path.dirname(TARGET)
    os.makedirs(folder, exist_ok=True)
    staging = TARGET + ".part"
    with open(staging, "wb") as handle:
        handle.write(blob)
    os.replace(staging, TARGET)


def run():
    try:
        blob = load_picture()
    except OSError as exc:
        return die("cannot read entry.jpg (%s)" % exc)
    if not blob:
        return die("entry.jpg is empty")
    if len(blob) > MAX_BYTES:
        return die("entry.jpg is %d bytes, over the 1 MiB cap" % len(blob))
    problem = scan_jpeg(blob)
    if problem is not None:
        return die(problem)
    publish(blob)
    print("wrote %s (%d bytes, %dx%d JPEG)" % (
        TARGET, len(blob), WANTED[0], WANTED[1]))
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
