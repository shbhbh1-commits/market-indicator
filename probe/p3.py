import requests,json
H={'User-Agent':'Mozilla/5.0'}
out={}
qs={'strtYymm':'202601','endYymm':'202610','HsSgn':'853400','sidoCd':'43'}
for u in ['https://unipass.customs.go.kr/gxt/rest/tradeStats/getSigunguPerPrlstPerAcrs','https://apis.data.go.kr/1220000/sigunguperprlstperacrs/getSigunguPerPrlstPerAcrs']:
    for extra in ({},{'serviceKey':'x'}):
        try:
            r=requests.get(u,params={**qs,**extra},headers=H,timeout=30); out[u+str(extra)]=[r.status_code,r.text[:1500]]
        except Exception as e: out[u+str(extra)]=repr(e)[:200]
json.dump(out,open('probe/out/p3.json','w'),ensure_ascii=False,indent=1)
# r
