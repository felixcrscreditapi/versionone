#!/usr/bin/env python3
"""Optimize downloaded images with macOS `sips`: cap dimensions, convert heavy PNGs to JPEG,
record final width/height in the manifest (prevents layout shift)."""
import json, os, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MEDIA_DIR = os.path.join(ROOT, "site", "assets", "media")
MAN = os.path.join(MEDIA_DIR, "manifest.json")
manifest = json.load(open(MAN))
MAXDIM = 1600

def dims(path):
    try:
        out = subprocess.check_output(["sips", "-g", "pixelWidth", "-g", "pixelHeight", path],
                                      stderr=subprocess.DEVNULL).decode()
        w = h = None
        for line in out.splitlines():
            line = line.strip()
            if line.startswith("pixelWidth:"): w = int(line.split(":")[1])
            if line.startswith("pixelHeight:"): h = int(line.split(":")[1])
        return w, h
    except Exception:
        return None, None

for bid, m in manifest.items():
    if m["type"] != "image":
        continue
    path = os.path.join(ROOT, "site", m["local"])
    if not os.path.exists(path):
        continue
    w, h = dims(path)
    ext = os.path.splitext(path)[1].lower()
    heavy_png = ext == ".png" and m["bytes"] > 700_000
    # 1) Resize if oversized
    if w and h and max(w, h) > MAXDIM:
        subprocess.run(["sips", "-Z", str(MAXDIM), path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    # 2) Convert heavy PNGs (document screenshots, no transparency needed) -> JPEG q82
    if heavy_png:
        newpath = os.path.splitext(path)[0] + ".jpg"
        subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "82", path, "--out", newpath],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        os.remove(path)
        path = newpath
        m["local"] = "assets/media/" + os.path.basename(newpath)
    # 3) Final dimensions + size
    fw, fh = dims(path)
    m["w"], m["h"] = fw, fh
    m["bytes"] = os.path.getsize(path)

json.dump(manifest, open(MAN, "w"), indent=1)

# report
total = 0
for bid, m in manifest.items():
    total += m["bytes"]
    if m["type"] == "image":
        print(f"  {m['bytes']:>9,} B  {m.get('w')}x{m.get('h')}  {os.path.basename(m['local'])}")
print(f"\nTotal media on disk: {total/1_048_576:.1f} MB")
