#!/usr/bin/env python3
"""
Mama×Holic Web migration - reproducible build driver.

Stages:
    setup     download & verify Ren'Py SDK + Renpyweb component
    rebuild   unpack APK -> reconstruct Ren'Py game/ project
    optimize  PNG -> WebP + OGG -> Opus + JSON path rewrite (P3)
    web       run Ren'Py launcher web_build -> dist/
    serve     local HTTP server for dist/
    all       setup -> rebuild -> web              (unoptimized baseline)
    release   rebuild -> optimize(+audio) -> web   (optimized deliverable, Pages-ready)

Usage:
    python build.py all
    python build.py release                # recommended final build
    python build.py optimize               # only re-run optimization
    python build.py serve [--port 8765]
"""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
import zipfile

ROOT = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(ROOT, "config.json"), encoding="utf-8") as f:
    CFG = json.load(f)


def path(p):
    return p if os.path.isabs(p) else os.path.join(ROOT, p)


APK = os.environ.get("MAMAHOLIC_APK") or path(CFG["apk"])
SDK_ZIP = path(CFG["sdk_zip"])
WEB_ZIP = path(CFG["web_zip"])
SDK_DIR = path(CFG["sdk_dir"])
PROJ = path(CFG["project_dir"])
DIST = path(CFG["dist_dir"])
GAME = os.path.join(PROJ, "game")
PREFIX = CFG["game_root_in_apk"]

SDK_EXE = os.path.join(SDK_DIR, "renpy.exe")


def log(msg):
    print(f"[build] {msg}", flush=True)


def fail(msg):
    print(f"[build][ERROR] {msg}", file=sys.stderr, flush=True)
    sys.exit(1)


def sha256(p, limit=None):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        read = 0
        while True:
            b = f.read(1 << 20)
            if not b:
                break
            h.update(b)
            read += len(b)
            if limit and read >= limit:
                break
    return h.hexdigest()


def ensure_file(p, url, expect_min_mb):
    if os.path.exists(p) and os.path.getsize(p) > expect_min_mb * 1024 * 1024:
        log(f"reuse {os.path.basename(p)} ({os.path.getsize(p)/1048576:.1f} MB)")
        return
    os.makedirs(os.path.dirname(p), exist_ok=True)
    log(f"downloading {os.path.basename(p)} <- {url}")
    tmp = p + ".part"
    urllib.request.urlretrieve(url, tmp)
    os.replace(tmp, p)
    log(f"  done {os.path.getsize(p)/1048576:.1f} MB  sha256={sha256(p)[:16]}")


def stage_setup():
    log("=== stage: setup ===")
    if not os.path.exists(APK):
        fail(f"APK not found: {APK}")
    log(f"APK {os.path.getsize(APK)/1048576:.1f} MB  sha256={sha256(APK)[:16]}")

    base = CFG["sdk_base_url"]
    ver = CFG["sdk_version"]
    ensure_file(SDK_ZIP, f"{base}/renpy-{ver}-sdk.zip", 100)
    ensure_file(WEB_ZIP, f"{base}/renpy-{ver}-web.zip", 8)

    # verify script version marker inside APK
    with zipfile.ZipFile(APK) as z:
        sv = z.read(PREFIX + "x-script_version.txt").decode("utf-8", "replace").strip()
        log(f"APK script_version = {sv}")
        if sv != CFG["expected_script_version"]:
            fail(f"script version mismatch: {sv} != {CFG['expected_script_version']}")
        if not any(n.endswith("/" + CFG["expected_bytecode"]) for n in z.namelist()):
            fail(f"missing {CFG['expected_bytecode']}")

    if not os.path.exists(SDK_EXE):
        log("extracting SDK ...")
        t = time.time()
        with zipfile.ZipFile(SDK_ZIP) as z:
            z.extractall(os.path.dirname(SDK_DIR))
        log(f"  SDK extracted in {time.time()-t:.1f}s")
    if not os.path.isdir(os.path.join(SDK_DIR, "web")):
        log("installing Renpyweb component ...")
        with zipfile.ZipFile(WEB_ZIP) as z:
            z.extractall(SDK_DIR)
    log("setup OK")


def strip_x(rel):
    """Strip leading 'x-' from every path component (APK pack layer)."""
    parts = []
    for p in rel.split("/"):
        if CFG["strip_x_prefix"] and p.startswith("x-"):
            p = p[2:]
        parts.append(p)
    return parts


def stage_rebuild():
    log("=== stage: rebuild ===")
    if not os.path.exists(APK):
        fail(f"APK not found: {APK}")
    if os.path.isdir(GAME):
        log("clean old game/ ...")
        shutil.rmtree(GAME)
    os.makedirs(GAME, exist_ok=True)

    t = time.time()
    n = 0
    total = 0
    with zipfile.ZipFile(APK) as z:
        for info in z.infolist():
            name = info.filename
            if not name.startswith(PREFIX) or info.is_dir():
                continue
            rel = name[len(PREFIX):]
            if not rel:
                continue
            parts = strip_x(rel)
            dst = os.path.join(GAME, *parts)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with z.open(info) as src, open(dst, "wb") as out:
                shutil.copyfileobj(src, out)
            n += 1
            total += info.file_size
            if n % 4000 == 0:
                log(f"  {n} files ...")

    # custom .py modules must sit at game/ root for bare imports
    if CFG["py_to_game_root"]:
        pkg = os.path.join(GAME, "python-packages")
        if os.path.isdir(pkg):
            cnt = 0
            for fn in os.listdir(pkg):
                if fn.endswith(".py"):
                    shutil.copy2(os.path.join(pkg, fn), os.path.join(GAME, fn))
                    cnt += 1
            log(f"promoted {cnt} .py modules to game/ root")

    # Disable progressive download. The game stores media under game/assets/**,
    # while Renpyweb's webloader resolves relpaths against 'game/' -> requests
    # like 'assets/bgd/x.webp' 404 / fail with network error at runtime.
    # Keeping everything in game.zip (single fetch) is robust for local use.
    pd = os.path.join(PROJ, "progressive_download.txt")
    with open(pd, "w", encoding="utf-8") as f:
        f.write(
            "# Progressive download DISABLED for this project.\n"
            "# All media stays in game.zip and is fetched once at startup.\n"
            "# Reason: game uses game/assets/** which breaks webloader relpath mapping.\n"
            "- image game/**\n"
            "- music game/**\n"
            "- voice game/**\n"
        )
    log("wrote progressive_download.txt (progressive download disabled)")

    size = sum(
        os.path.getsize(os.path.join(r, f))
        for r, _, fs in os.walk(GAME) for f in fs
    ) / 1048576
    log(f"rebuild OK: {n} files, {total/1048576:.1f} MB in zip, "
        f"{size:.1f} MB on disk, {time.time()-t:.1f}s")


def stage_optimize():
    log("=== stage: optimize (PNG->WebP, OGG->Opus) ===")
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    for script in ("optimize_assets.py", "optimize_audio.py"):
        rc = subprocess.run([sys.executable, os.path.join(ROOT, "tools", script)], env=env).returncode
        if rc != 0:
            fail(f"{script} failed")
    log("optimize OK")


def stage_web():
    log("=== stage: web ===")
    if not os.path.exists(SDK_EXE):
        fail("SDK missing, run `setup` first")
    if not os.path.isdir(GAME):
        fail("game/ missing, run `rebuild` first")
    if os.path.exists(DIST):
        log("clean old dist ...")
        shutil.rmtree(DIST)
    os.makedirs(os.path.dirname(DIST), exist_ok=True)

    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    cmd = [SDK_EXE, SDK_DIR, "web_build", PROJ, "--destination", DIST]
    log("running: " + " ".join(cmd))
    t = time.time()
    proc = subprocess.Popen(cmd, cwd=SDK_DIR, env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, encoding="utf-8", errors="replace")
    last = ""
    for line in proc.stdout:
        line = line.rstrip()
        if "Creating package" in line:
            last = line
        elif line and ("Error" in line or "Traceback" in line or "ERROR" in line):
            print("  " + line, flush=True)
    rc = proc.wait()
    if rc != 0:
        fail(f"web_build exited with {rc}")
    log(f"web_build OK in {time.time()-t:.1f}s")

    if not os.path.isfile(os.path.join(DIST, "index.html")):
        fail("index.html missing in dist")
    if not os.path.isfile(os.path.join(DIST, "renpy.wasm")):
        fail("renpy.wasm missing in dist")
    entries = sum(len(fs) for _, _, fs in os.walk(DIST))
    size = sum(os.path.getsize(os.path.join(r, f))
               for r, _, fs in os.walk(DIST) for f in fs) / 1048576
    log(f"dist OK: {entries} files, {size:.1f} MB -> {DIST}")


def stage_serve(port):
    dist = DIST
    if not os.path.isdir(dist):
        fail("dist missing, run `web` first")
    log(f"serving {dist} at http://localhost:{port}")
    subprocess.run([sys.executable, "-m", "http.server", str(port),
                    "--directory", dist])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage", choices=["setup", "rebuild", "optimize", "web",
                                      "serve", "all", "release"])
    ap.add_argument("--port", type=int, default=CFG["serve_port"])
    args = ap.parse_args()
    if args.stage in ("setup", "all", "release"):
        stage_setup()
    if args.stage in ("rebuild", "all", "release"):
        stage_rebuild()
    if args.stage in ("optimize", "release"):
        stage_optimize()
    if args.stage in ("web", "all", "release"):
        stage_web()
    if args.stage == "serve":
        stage_serve(args.port)


if __name__ == "__main__":
    main()
