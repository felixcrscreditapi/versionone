import json, urllib.request, time, sys

BASE = "https://performanceculture.notion.site/api/v3"
SPACE_ID = "05abc37b-9c10-4ccf-9dda-9908440af669"
ROOT = "de4a501d-5269-4599-af49-0f84021f1408"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"

def post(path, body):
    req = urllib.request.Request(f"{BASE}/{path}",
        data=json.dumps(body).encode(),
        headers={"Content-Type":"application/json","User-Agent":UA})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read())
        except Exception as e:
            sys.stderr.write(f"  retry {path}: {e}\n"); time.sleep(1.5)
    return {}

RECORDS = {}  # merged block store id -> value
COLL = {}     # collection id -> value

def absorb(rm):
    for bid, wrap in (rm.get('block') or {}).items():
        v = wrap.get('value', {})
        if 'value' in v and isinstance(v.get('value'), dict): v = v['value']
        if v: RECORDS[bid] = v
    for cid, wrap in (rm.get('collection') or {}).items():
        v = wrap.get('value', {})
        if 'value' in v and isinstance(v.get('value'), dict): v = v['value']
        if v: COLL[cid] = v

def load_page(pid):
    cursor = {"stack":[]}
    for _ in range(10):
        d = post("loadPageChunk", {"pageId":pid,"limit":100,"cursor":cursor,"chunkNumber":0,"verticalColumns":False})
        rm = d.get('recordMap', {})
        absorb(rm)
        cursor = d.get('cursor', {"stack":[]})
        if not cursor.get('stack'): break
        time.sleep(0.3)

def query_collection(cid, vid):
    body = {"collection":{"id":cid,"spaceId":SPACE_ID},
            "collectionView":{"id":vid,"spaceId":SPACE_ID},
            "loader":{"reducers":{"collection_group_results":{"type":"results","limit":300}},
                      "sort":[],"searchQuery":"","userTimeZone":"America/New_York","type":"reducer"}}
    d = post("queryCollection?src=initial_load", body)
    absorb(d.get('recordMap', {}))
    res = d.get('result', {})
    ids = []
    rr = res.get('reducerResults', {}) or {}
    cgr = rr.get('collection_group_results', {}) or {}
    ids = cgr.get('blockIds') or res.get('blockIds') or []
    return ids

def title_of(v):
    props = v.get('properties', {}) or {}
    t = props.get('title')
    if not t: return ''
    return ''.join(seg[0] for seg in t if seg and isinstance(seg[0], str))

# ---- Crawl ----
load_page(ROOT)

# query the home collection (all 4 views, dedupe rows)
home_coll = "6010c181-b171-4d07-b68c-75ade6bd6582"
row_ids = set()
for vid in ['762985ee-cde8-4539-b2a5-f802587085f3','a95278f1-95a5-4cc8-a762-205e9237a029','aa139b36-0444-455b-89f3-d56880165d68','10518b82-90ad-8056-a411-000c95541a22']:
    for rid in query_collection(home_coll, vid):
        row_ids.add(rid)
    time.sleep(0.3)

# Find all page-like blocks discovered so far (sub-pages + collection rows)
pages = set(row_ids)
for bid, v in list(RECORDS.items()):
    if v.get('type') in ('page','collection_view_page') and bid != ROOT:
        pages.add(bid)

print(f"Discovered {len(pages)} page entries to load (level 1).", file=sys.stderr)

# Load each discovered page (level 1) — this pulls their child blocks & nested collections
nested_collections = []
for pid in list(pages):
    load_page(pid)
    time.sleep(0.2)

# After loading, find nested collection_view blocks and sub-pages (level 2)
level2_pages = set()
for bid, v in list(RECORDS.items()):
    if v.get('type') in ('page','collection_view_page') and bid not in pages and bid != ROOT:
        level2_pages.add(bid)
    if v.get('type') == 'collection_view' :
        pass
# Also: pages that are collection_view_page have their own collection
for pid in list(pages):
    v = RECORDS.get(pid, {})
    if v.get('collection_id') and v.get('view_ids'):
        for rid in query_collection(v['collection_id'], v['view_ids'][0]):
            level2_pages.add(rid)
        time.sleep(0.2)

print(f"Discovered {len(level2_pages)} level-2 pages.", file=sys.stderr)
for pid in list(level2_pages):
    load_page(pid)
    time.sleep(0.15)

# Save merged store
with open('/tmp/notion_store.json','w') as f:
    json.dump({"RECORDS":RECORDS,"COLL":COLL,"row_ids":list(row_ids),
               "level1":list(pages),"level2":list(level2_pages)}, f)
print(f"SAVED. blocks={len(RECORDS)} collections={len(COLL)} home_rows={len(row_ids)} level2={len(level2_pages)}", file=sys.stderr)
