import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "work", "dist")
GAME = os.path.join(DIST, "game")

# the exact file from the error
target = "a_3eb95f56ff7f57b25062b8b2.webp"
print("=== does target exist in dist/game/assets/bgd ? ===")
p = os.path.join(GAME, "assets", "bgd", target)
print(p, os.path.exists(p), os.path.getsize(p) if os.path.exists(p) else "-")

print("\n=== pwa_catalog.json structure ===")
cat_path = os.path.join(DIST, "pwa_catalog.json")
if os.path.exists(cat_path):
    cat = json.load(open(cat_path, encoding="utf-8"))
    print("type:", type(cat).__name__, "keys:", list(cat.keys())[:20] if isinstance(cat, dict) else len(cat))
    s = json.dumps(cat, ensure_ascii=False)
    print("size:", len(s))
    # find target references
    idx = s.find(target)
    print("target in catalog:", idx)
    if idx >= 0:
        print("context:", s[max(0,idx-300):idx+200])
else:
    print("NO pwa_catalog.json")

print("\n=== progressive_download.txt ===")
pd = os.path.join(ROOT, "work", "project", "progressive_download.txt")
pp = os.path.join(ROOT, "work", "project", "game", "progressive_download.txt")
for f in (pd, pp):
    print(f, os.path.exists(f))
    if os.path.exists(f):
        print(open(f, encoding="utf-8").read()[:1000])

print("\n=== game/assets/bgd listing (first 20) ===")
bd = os.path.join(GAME, "assets", "bgd")
if os.path.isdir(bd):
    fs = os.listdir(bd)
    print("count:", len(fs), fs[:20])
    print("webp count:", len([f for f in fs if f.endswith('.webp')]))
    print("placeholder/small files:", [(f, os.path.getsize(os.path.join(bd,f))) for f in fs[:5]])
