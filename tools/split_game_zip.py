#!/usr/bin/env python3
"""Split game.zip into <100 MiB parts so each file stays under GitHub's
100 MiB per-file git limit. GitHub Actions merges them back before deploying
to Pages (where the 1 GB site limit applies, not the 100 MiB git limit)."""
import os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "work", "dist2")
SRC = os.path.join(DIST, "game.zip")
PART = 90 * 1024 * 1024  # 90 MiB safety margin under 100 MiB

if not os.path.exists(SRC):
    print("game.zip missing", file=sys.stderr)
    sys.exit(1)

size = os.path.getsize(SRC)
data = open(SRC, "rb").read()
n = 0
for i in range(0, len(data), PART):
    part = os.path.join(DIST, f"game.zip.part{n:03d}")
    with open(part, "wb") as f:
        f.write(data[i:i + PART])
    n += 1
    print(f"wrote {os.path.basename(part)} {len(data[i:i+PART])/1048576:.1f} MB")
print(f"split {size/1048576:.1f} MB -> {n} parts")
