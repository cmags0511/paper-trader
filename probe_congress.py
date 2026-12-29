import requests, gzip, json, collections
UA={"User-Agent":"Mozilla/5.0 (paper-trader research) research@example.com"}
B="https://raw.githubusercontent.com/LuxAlgo/market-trackers-data/main/"
r=requests.get(B+"congress/trades/snapshot.json.gz",headers=UA,timeout=120); print("status",r.status_code,len(r.content))
d=json.loads(gzip.decompress(r.content)); print(type(d), len(d))
rows=d if isinstance(d,list) else d.get("rows") or d.get("data") or d
if isinstance(rows,dict): print("KEYS",list(rows)[:20]); rows=next(v for v in rows.values() if isinstance(v,list))
print("SAMPLE",json.dumps(rows[0])[:900]); print("SAMPLE2",json.dumps(rows[len(rows)//2])[:900])
for k in rows[0]:
    vals=[x.get(k) for x in rows]
    if isinstance(vals[0],(str,int,float,type(None))):
        c=collections.Counter(map(str,vals)); print("FIELD",k,len(c),c.most_common(5) if len(c)<60 else (min(map(str,vals)),max(map(str,vals))))
r=requests.get(B+"manifest.json",headers=UA,timeout=60).json(); print("MANIFEST",json.dumps(r)[:1200])
