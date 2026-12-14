#!/usr/bin/env python3
"""
P3 audio optimization: OGG (Vorbis) -> Opus, with JSON path rewrite.

Ren'Py 8.5.2 supports .opus natively; on the web platform audio is decoded
by the browser, which supports Opus universally. Voice is mono 96kbps Vorbis
-> 48kbps Opus; BGM is stereo 160kbps Vorbis -> 96kbps Opus.

Run AFTER `build.py rebuild` (and after optimize_assets.py is fine too).
Idempotent: skips files already converted. Rewrites .ogg -> .opus in
resources.json and voices.json. Originals kept as *.ogg2opus.bak.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.path.join(ROOT, "work", "project", "game")
ASSETS = os.path.join(GAME, "assets")
DATA = os.path.join(GAME, "data")
FFMPEG = shutil.which("ffmpeg") or "ffmpeg"

VOICE_BITRATE = "48k"
BGM_BITRATE = "96k"


def log(m):
    print(f"[audio] {m}", flush=True)


def bitrate_for(rel):
    """voice* -> low bitrate; bgm -> high; sed (short SFX) keep as-is."""
    low = rel.replace("\\", "/").lower()
    top = low.split("/")[0]
    if top.startswith("voice"):
        return VOICE_BITRATE
    if top == "bgm":
        return BGM_BITRATE
    return None  # skip sed & others


def convert_ogg_to_opus():
    converted = saved = skipped = 0
    failures = []
    for root, _, files in os.walk(ASSETS):
        for fn in files:
            if not fn.lower().endswith(".ogg"):
                continue
            src = os.path.join(root, fn)
            rel = os.path.relpath(src, ASSETS)
            bitrate = bitrate_for(rel)
            if bitrate is None:
                skipped += 1
                continue
            dst = src[:-4] + ".opus"
            if os.path.exists(dst):
                skipped += 1
                continue
            before = os.path.getsize(src)
            proc = subprocess.run(
                [FFMPEG, "-y", "-v", "error", "-i", src,
                 "-c:a", "libopus", "-b:a", bitrate, "-ac", "2" if rel.replace("\\", "/").lower().split("/")[0] == "bgm" else "1",
                 dst],
                stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
            )
            if proc.returncode != 0 or not os.path.exists(dst) or os.path.getsize(dst) == 0:
                failures.append((rel, proc.stderr.decode("utf-8", "replace")[:200]))
                if os.path.exists(dst):
                    os.remove(dst)
                continue
            saved += before - os.path.getsize(dst)
            os.remove(src)
            converted += 1
            if converted % 1000 == 0:
                log(f"  converted {converted} ... saved {saved/1048576:.0f} MB")
    log(f"OGG->Opus: {converted} converted, {skipped} skipped, saved {saved/1048576:.1f} MB")
    if failures:
        log(f"WARN {len(failures)} failures, first: {failures[0]}")
    return converted, failures


def collect_paths(d):
    out = []
    for v in d.values():
        if isinstance(v, dict) and isinstance(v.get("path"), str):
            out.append(v["path"])
        elif isinstance(v, str):
            out.append(v)
    return out


def rewrite_json():
    """Rewrite only .ogg refs whose .opus counterpart actually exists."""
    for fn in ("resources.json", "voices.json"):
        p = os.path.join(DATA, fn)
        if not os.path.exists(p):
            continue
        d = json.load(open(p, encoding="utf-8"))
        changed = 0
        for k, v in list(d.items()):
            if isinstance(v, dict) and isinstance(v.get("path"), str):
                rel = v["path"]
                if rel.lower().endswith(".ogg"):
                    opus = os.path.join(GAME, rel[:-4].replace("/", os.sep) + ".opus")
                    if os.path.exists(opus):
                        v["path"] = rel[:-4] + ".opus"
                        changed += 1
            elif isinstance(v, str) and v.lower().endswith(".ogg"):
                opus = os.path.join(GAME, v[:-4].replace("/", os.sep) + ".opus")
                if os.path.exists(opus):
                    d[k] = v[:-4] + ".opus"
                    changed += 1
        if changed:
            shutil.copy2(p, p + ".ogg2opus.bak")
            # preserve original formatting style (compact separators like source)
            with open(p, "w", encoding="utf-8") as f:
                json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
            log(f"  rewrote {fn}: {changed} refs")


def verify():
    missing = []
    checked = 0
    for fn in ("resources.json", "voices.json"):
        p = os.path.join(DATA, fn)
        if not os.path.exists(p):
            continue
        d = json.load(open(p, encoding="utf-8"))
        if fn == "resources.json":
            vals = [v["path"] for v in d.values() if isinstance(v, dict) and "path" in v]
        else:
            vals = [v for v in d.values() if isinstance(v, str) and "/" in v]
        for rel in vals:
            if rel.lower().endswith(".anm"):
                continue
            checked += 1
            if not os.path.exists(os.path.join(GAME, rel.replace("/", os.sep))):
                missing.append(rel)
                if len(missing) >= 20:
                    break
    log(f"verify: checked {checked} paths, {len(missing)} missing")
    if missing:
        log("  first: " + ", ".join(missing[:10]))
    return len(missing) == 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--verify-only", action="store_true")
    ap.add_argument("--no-convert", action="store_true")
    args = ap.parse_args()
    if not os.path.isdir(GAME):
        print("[audio] game/ missing, run build.py rebuild first", file=sys.stderr)
        sys.exit(1)
    if args.verify_only:
        sys.exit(0 if verify() else 1)
    if not args.no_convert:
        _, failures = convert_ogg_to_opus()
        if failures:
            print("[audio][ERROR] conversion failures, aborting", file=sys.stderr)
            sys.exit(1)
    rewrite_json()
    if not verify():
        print("[audio][ERROR] verify failed, restore from *.ogg2opus.bak", file=sys.stderr)
        sys.exit(1)
    log("audio optimization OK - safe to run build.py web")


if __name__ == "__main__":
    main()
