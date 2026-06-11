#!/usr/bin/env python3
"""Download & self-host all Notion-hosted media (images, audio, PDF) via getSignedFileUrls."""
import json, os, re, urllib.request, urllib.error, time, sys

BASE = "https://performanceculture.notion.site/api/v3"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MEDIA_DIR = os.path.join(ROOT, "site", "assets", "media")
os.makedirs(MEDIA_DIR, exist_ok=True)

store = json.load(open(os.path.join(ROOT, "build", "source", "notion_store.json")))
R = store["RECORDS"]

def media_src(v):
    fmt = v.get("format", {}) or {}
    src = fmt.get("display_source") or ""
    if not src:
        s = (v.get("properties", {}) or {}).get("source")
        if s:
            src = "".join(x[0] for x in s if isinstance(x[0], str))
    return src

def sanitize(name):
    name = re.sub(r"[^A-Za-z0-9._-]", "_", name)
    return re.sub(r"_+", "_", name).strip("_")[:80]

# collect media blocks
items = []  # (block_id, url, type)
for bid, v in R.items():
    t = v.get("type")
    if t in ("image", "audio", "file"):
        s = media_src(v)
        if s and s.startswith("http") and "amazonaws.com" in s or (s and "secure.notion-static" in s):
            items.append((bid, s, t))
        elif s and s.startswith("http") and not s.startswith("data:") and "youtube" not in s:
            items.append((bid, s, t))

print(f"Media blocks to fetch: {len(items)}")

def sign(batch):
    body = {"urls": [{"url": u, "permissionRecord": {"table": "block", "id": b}} for b, u, _ in batch]}
    req = urllib.request.Request(f"{BASE}/getSignedFileUrls", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", "User-Agent": UA})
    for _ in range(3):
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.loads(r.read()).get("signedUrls", [])
        except Exception as e:
            sys.stderr.write(f"  sign retry: {e}\n"); time.sleep(1.5)
    return [None] * len(batch)

manifest = {}
ok = 0
for i in range(0, len(items), 20):
    batch = items[i:i+20]
    signed = sign(batch)
    for (bid, url, t), surl in zip(batch, signed):
        if not surl:
            print(f"  ! no signed url for {bid} ({t})"); continue
        # filename from original url last segment
        orig = url.split("?")[0].split("/")[-1] or f"{t}.bin"
        fname = f"{bid[:8]}_{sanitize(orig)}"
        dest = os.path.join(MEDIA_DIR, fname)
        try:
            rq = urllib.request.Request(surl, headers={"User-Agent": UA})
            with urllib.request.urlopen(rq, timeout=90) as r:
                data = r.read()
                ctype = r.headers.get("content-type", "")
            open(dest, "wb").write(data)
            manifest[bid] = {"local": f"assets/media/{fname}", "type": t,
                             "orig": orig, "bytes": len(data), "ctype": ctype}
            ok += 1
            print(f"  ✓ {t:5} {len(data):>9,} B  {fname}")
        except Exception as e:
            print(f"  ✗ {bid} {t}: {e}")
        time.sleep(0.15)

json.dump(manifest, open(os.path.join(MEDIA_DIR, "manifest.json"), "w"), indent=1)
print(f"\nDownloaded {ok}/{len(items)} files. Manifest written.")
