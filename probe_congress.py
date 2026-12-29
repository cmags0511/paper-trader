import requests
UA={"User-Agent":"Mozilla/5.0 (paper-trader research) research@example.com"}
urls=["https://senate-stock-watcher-data.s3-us-west-2.amazonaws.com/aggregate/all_transactions.json",
"https://house-stock-watcher-data.s3-us-west-2.amazonaws.com/data/all_transactions.json",
"https://disclosures-clerk.house.gov/public_disc/financial-pdfs/2025FD.zip",
"https://disclosures-clerk.house.gov/public_disc/financial-pdfs/2025FD.xml",
"https://raw.githubusercontent.com/LuxAlgo/market-trackers-data/main/README.md",
"https://api.github.com/repos/LuxAlgo/market-trackers-data/contents",
"https://www.bargo.ai/free-apis/congress",
"https://quotelinks.com",
"https://www.capitoltrades.com/trades",
"https://efdsearch.senate.gov/search/home/"]
for u in urls:
    try:
        r=requests.get(u,headers=UA,timeout=40)
        print(r.status_code,len(r.content),u,r.headers.get("content-type"),r.text[:160].replace("\n"," ") if "zip" not in u else "")
    except Exception as e:
        print("ERR",u,str(e)[:100])
