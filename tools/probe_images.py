"""Measure PNG -> WebP savings on a representative sample."""
import zipfile, os, io
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APK = os.environ.get("MAMAHOLIC_APK") or os.path.join(ROOT, "mamaholic.apk")
z = zipfile.ZipFile(APK)

samples = [n for n in z.namelist()
           if n.startswith("assets/x-game/x-assets/") and n.endswith(".png")]
# sample across groups
buckets = {}
for n in samples:
    g = n.split("/")[3]
    buckets.setdefault(g, []).append(n)

import random
random.seed(1)
print(f"{'group':14s} {'sample':6s} {'PNG KB':>9s} {'WebP KB':>9s} {'save%':>7s} {'sizes'}")
tot_png = tot_webp = 0
for g, arr in sorted(buckets.items()):
    pick = random.sample(arr, min(6, len(arr)))
    sp = sw = 0
    dims = set()
    for n in pick:
        data = z.read(n)
        im = Image.open(io.BytesIO(data))
        dims.add(im.size)
        # lossless webp first
        buf = io.BytesIO()
        im.save(buf, "WEBP", quality=90, method=6)
        sp += len(data); sw += buf.getvalue().__len__()
    tot_png += sp; tot_webp += sw
    print(f"{g:14s} {len(pick):6d} {sp/1024:9.0f} {sw/1024:9.0f} "
          f"{(1-sw/sp)*100:6.1f}%  {list(dims)[:3]}")
print(f"\nOVERALL sample: PNG {tot_png/1024:.0f}KB -> WebP {tot_webp/1024:.0f}KB "
      f"= {(1-tot_webp/tot_png)*100:.1f}% saved")
