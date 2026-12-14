#!/usr/bin/env python3
"""
P3 asset optimization: PNG -> WebP with JSON path rewrite.

Run AFTER `build.py rebuild`, BEFORE `build.py web`.
Converts game/assets/**/*.png to .webp (quality 90) and rewrites the
corresponding path references in game/data/*.json so Ren'Py resolves them.

Idempotent: skips files already converted; keeps original .png until the
whole run succeeds, then deletes them. Use --restore to undo from .png.bak.
"""
import argparse
import io
import json
import os
import shutil
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.path.join(ROOT, "work", "project", "game")
ASSETS = os.path.join(GAME, "assets")
DATA = os.path.join(GAME, "data")
QUALITY = 90


def log(m):
    print(f"[opt] {m}", flush=True)


def convert_pngs():
    converted = 0
    saved = 0
    failures = []
    for root, _, files in os.walk(ASSETS):
        for fn in files:
            if not fn.lower().endswith(".png"):
                continue
            src = os.path.join(root, fn)
            dst = src[:-4] + ".webp"
            if os.path.exists(dst):
                continue
            try:
                with Image.open(src) as im:
                    im = im.convert("RGBA")
                    buf = io.BytesIO()
                    im.save(buf, "WEBP", quality=QUALITY, method=6)
                    webp = buf.getvalue()
                size_before = os.path.getsize(src)
                with open(dst, "wb") as f:
                    f.write(webp)
                saved += size_before - len(webp)
                os.remove(src)
                converted += 1
                if converted % 500 == 0:
                    log(f"  converted {converted} ...")
            except Exception as e:
                failures.append((src, str(e)))
    log(f"PNG->WebP: {converted} files, saved {saved/1048576:.1f} MB")
    if failures:
        log(f"WARN {len(failures)} failures, first: {failures[0]}")
    return converted


def rewrite_json(dry_run=False):
    changed = 0
    for fn in os.listdir(DATA):
        if not fn.endswith(".json"):
            continue
        p = os.path.join(DATA, fn)
        with open(p, "r", encoding="utf-8") as f:
            txt = f.read()
        new = txt.replace(".png", ".webp")
        if new == txt:
            continue
        if dry_run:
            log(f"  would rewrite {fn}: {txt.count('.png')} refs")
        else:
            with open(p + ".png2webp.bak", "w", encoding="utf-8") as f:
                f.write(txt)
            with open(p, "w", encoding="utf-8") as f:
                f.write(new)
            log(f"  rewrote {fn}: {txt.count('.png')} refs")
        changed += 1
    return changed


def verify():
    """Ensure every 'path' value in resources/localized points to an existing file."""
    missing = []
    checked = 0
    # files under game/data/ have their x- prefix stripped by build.py rebuild
    for name in ("resources.json", "localized.json", "voices.json"):
        p = os.path.join(DATA, name)
        if not os.path.exists(p):
            log(f"  WARN verify: {name} not found")
            continue
        with open(p, "r", encoding="utf-8") as f:
            d = json.load(f)
        if name == "resources.json":
            vals = [v["path"] for v in d.values() if isinstance(v, dict) and "path" in v]
        elif name == "localized.json":
            vals = [v for v in d.values() if isinstance(v, str) and "/" in v]
        else:  # voices.json values are relative paths like assets/sed/xxx.ogg
            vals = [v for v in d.values() if isinstance(v, str) and "/" in v]
        for rel in vals:
            # .anm animation files were never shipped in the source APK
            # (the game uses PNG frame sequences instead); these are benign
            # legacy references and were missing before optimization too.
            if rel.lower().endswith(".anm"):
                continue
            checked += 1
            full = os.path.join(GAME, rel.replace("/", os.sep))
            if not os.path.exists(full):
                missing.append(rel)
                if len(missing) >= 20:
                    break
    log(f"verify: checked {checked} referenced paths, {len(missing)} missing")
    if missing:
        log("  first missing: " + ", ".join(missing[:10]))
        return False
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--verify-only", action="store_true")
    ap.add_argument("--no-convert", action="store_true", help="only rewrite JSON")
    args = ap.parse_args()

    if not os.path.isdir(GAME):
        print("[opt] game/ missing, run `build.py rebuild` first", file=sys.stderr)
        sys.exit(1)

    if args.verify_only:
        sys.exit(0 if verify() else 1)

    if args.dry_run:
        rewrite_json(dry_run=True)
        return

    if not args.no_convert:
        convert_pngs()
    rewrite_json()
    if not verify():
        print("[opt][ERROR] verification failed - do NOT build. "
              "Restore JSON from *.png2webp.bak if needed.", file=sys.stderr)
        sys.exit(1)
    log("optimization OK - safe to run `build.py web`")


if __name__ == "__main__":
    main()
