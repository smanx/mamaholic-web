"""Probe asset codecs/sizes and test Opus transcoding savings on a sample."""
import json, os, shutil, subprocess, tempfile, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APK = os.environ.get("MAMAHOLIC_APK") or os.path.join(ROOT, "mamaholic.apk")
FFPROBE = shutil.which("ffprobe") or "ffprobe"
FFMPEG = shutil.which("ffmpeg") or "ffmpeg"

z = zipfile.ZipFile(APK)

# sample various audio groups
samples = [n for n in z.namelist()
           if n.startswith("assets/x-game/x-assets/") and n.endswith(".ogg")]
print("total ogg:", len(samples))
groups = {}
for n in samples:
    g = n.split("/")[3]  # x-voice00 / x-bgm / x-sed ...
    groups[g] = groups.get(g, 0) + 1
print("by group:", groups)

# probe sample codecs
import random
random.seed(0)
pick = [n for n in samples if "/x-bgm/" in n][:2] + \
       [n for n in samples if "/x-voice00/" in n][:3] + \
       [n for n in samples if "/x-sed/" in n][:2]
tmp = os.path.join(tempfile.gettempdir(), "mamaholic-probe")
os.makedirs(tmp, exist_ok=True)
print("\n--- codec probe ---")
for n in pick:
    data = z.read(n)
    fn = os.path.join(tmp, os.path.basename(n))
    with open(fn, "wb") as f:
        f.write(data)
    out = subprocess.run([FFPROBE, "-v", "error", "-show_entries",
                          "stream=codec_name,sample_rate,channels,bit_rate",
                          "-of", "default=nw=1", fn],
                         capture_output=True, text=True)
    print(os.path.basename(n), f"{len(data)/1024:.0f}KB", "->",
          out.stdout.strip().replace("\n", " "))
