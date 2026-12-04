# 종목별 외국인·기관·개인 순매수(수량) 일별 → dash/kr_flows.json
import requests,json,time,os
H={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36'}
U=json.load(open('kr/universe.json'))
num=lambda s:int(str(s).replace(',','').replace('+','') or 0)
out={'generated':time.strftime('%FT%TZ',time.gmtime()),'stocks':[]}
for code in U['flows']:
    rows=[];name=None
    try:
        j=requests.get(f'https://m.stock.naver.com/api/stock/{code}/integration',headers=H,timeout=20).json(); name=j.get('stockName')
        mv=next((x['value'] for x in j.get('totalInfos',[]) if x['code']=='marketValue'),None)
    except Exception: mv=None
    bd=''
    for _ in range(13 if code in U.get('flows_long',[]) else 3):
        try:
            L=requests.get(f'https://m.stock.naver.com/api/stock/{code}/trend?pageSize=20'+(f'&bizdate={bd}' if bd else ''),headers=H,timeout=20).json()
        except Exception: break
        if not L: break
        for r in L:
            d=r['bizdate']
            if rows and d>=rows[-1]['d']: continue
            rows.append({'d':d,'c':num(r['closePrice']),'f':num(r['foreignerPureBuyQuant']),'o':num(r['organPureBuyQuant']),'i':num(r['individualPureBuyQuant']),'fr':r.get('foreignerHoldRatio'),'v':num(r['accumulatedTradingVolume'])})
        bd=rows[-1]['d']; time.sleep(0.6)
    rows.sort(key=lambda r:r['d'])
    def s(k,n): return sum(r[k]*r['c'] for r in rows[-n:])/1e8 if rows else None
    out['stocks'].append({'code':code,'name':name,'mcap':mv,'last':rows[-1] if rows else None,
        'sum5':{k:round(s(k,5),1) for k in 'foi'} if rows else None,'sum20':{k:round(s(k,20),1) for k in 'foi'} if rows else None,
        'ret20':round((rows[-1]['c']/rows[-21]['c']-1)*100,1) if len(rows)>21 else None,'rows':rows[-60:], **({'rows_long':rows} if code in U.get('flows_long',[]) else {})})
    time.sleep(0.8)
json.dump(out,open('dash/kr_flows.json','w'),ensure_ascii=False,separators=(',',':'))
print('flows',len(out['stocks']))
