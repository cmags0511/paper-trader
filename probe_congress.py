import requests, re
UA={"User-Agent":"Mozilla/5.0 (paper-trader research) research@example.com"}
r=requests.get("https://raw.githubusercontent.com/LuxAlgo/market-trackers-data/main/README.md",headers=UA,timeout=40); print("README\n"+r.text[:3500])
r=requests.get("https://api.github.com/repos/LuxAlgo/market-trackers-data/contents",headers=UA,timeout=40)
for x in r.json(): print("ENTRY",x["name"],x["type"],x["size"])
for d in [x["name"] for x in r.json() if x["type"]=="dir"][:6]:
    rr=requests.get(f"https://api.github.com/repos/LuxAlgo/market-trackers-data/contents/{d}",headers=UA,timeout=40).json()
    print("DIR",d,[(y["name"],y["size"]) for y in rr][:12])
r=requests.get("https://www.bargo.ai/free-apis/congress",headers=UA,timeout=40)
t=re.sub(r"<[^>]+>"," ",r.text); t=re.sub(r"\s+"," ",t); print("BARGO",t[:1800])
