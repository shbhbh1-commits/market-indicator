# 액티브 ETF 구성종목(CU당 주식수·비중) 일일 스냅샷 — 출처: WiseReport(네이버 증권 ETF 화면), 순자산·NAV: 네이버 증권
import requests, json, re, time, os, sys
H={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36'}
F=json.load(open('etf/funds.json'))
snap={'run':time.strftime('%F %T'),'funds':{}}
asofs=set()
for g in F['groups']:
    for code,name in g['funds']:
        rec={'name':name,'group':g['g']}
        for a in range(3):
            try:
                t=requests.get(f'https://navercomp.wisereport.co.kr/v2/ETF/index.aspx?cmp_cd={code}',headers=H,timeout=40).text
                m=re.search(r'var CU_data\s*=\s*(\{.*?\});',t,re.S)
                rows=json.loads(m.group(1))['grid_data']
                rec['asof']=rows[0]['TRD_DT'] if rows else None
                rec['rows']=[[r.get('STK_NM_KOR'),r.get('AGMT_STK_CNT'),r.get('ETF_WEIGHT')] for r in rows]
                break
            except Exception as e:
                rec['err']=repr(e)[:150]; time.sleep(4)
        try:
            j=requests.get(f'https://m.stock.naver.com/api/stock/{code}/etfAnalysis',headers=H,timeout=30).json()
            rec['nav']=j.get('nav'); rec['totalNav']=j.get('totalNav'); rec['issuer']=j.get('issuerName')
        except Exception as e: rec['nav_err']=repr(e)[:100]
        if rec.get('asof'): asofs.add(rec['asof'])
        snap['funds'][code]=rec
        time.sleep(1.2)
asof=max(asofs) if asofs else time.strftime('%F')
os.makedirs('etf/snap',exist_ok=True)
json.dump(snap,open(f'etf/snap/{asof}.json','w'),ensure_ascii=False,separators=(',',':'))
print('saved',asof,sum(1 for v in snap['funds'].values() if v.get('rows')),'/',len(snap['funds']))
