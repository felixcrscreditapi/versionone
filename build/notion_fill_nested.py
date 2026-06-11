import json, urllib.request, time, sys
BASE="https://performanceculture.notion.site/api/v3"
UA="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
store=json.load(open('/tmp/notion_store.json')); R=store['RECORDS']; COLL=store['COLL']

def post(path, body):
    req=urllib.request.Request(f"{BASE}/{path}",data=json.dumps(body).encode(),
        headers={"Content-Type":"application/json","User-Agent":UA})
    for _ in range(3):
        try:
            with urllib.request.urlopen(req,timeout=30) as r: return json.loads(r.read())
        except Exception as e: time.sleep(1.0)
    return {}

def absorb(rm):
    n=0
    for bid,wrap in (rm.get('block',{}) or {}).items():
        v=wrap.get('value',{})
        if 'value' in v and isinstance(v.get('value'),dict): v=v['value']
        if v and bid not in R: R[bid]=v; n+=1
        elif v: R[bid]=v
    return n

def missing_parents():
    ids=set(R.keys()); parents={}
    for bid,v in R.items():
        miss=[c for c in (v.get('content',[]) or []) if c not in ids]
        if miss: parents[bid]=miss
    return parents

for rnd in range(12):
    parents=missing_parents()
    if not parents: 
        print(f"All loaded after {rnd} rounds."); break
    print(f"Round {rnd+1}: {len(parents)} parents with missing children, {sum(len(v) for v in parents.values())} missing total", file=sys.stderr)
    for pid in parents:
        d=post("loadPageChunk",{"pageId":pid,"limit":100,"cursor":{"stack":[]},"chunkNumber":0,"verticalColumns":False})
        absorb(d.get('recordMap',{}))
        time.sleep(0.15)

json.dump({"RECORDS":R,"COLL":COLL,"row_ids":store['row_ids']}, open('/tmp/notion_store.json','w'))
mp=missing_parents()
print(f"DONE total blocks={len(R)} remaining missing parents={len(mp)} missing children={sum(len(v) for v in mp.values())}")
