# ETF 구성종목(PDF) 수집 경로 점검 — 결과는 etf/probe_out.json
import requests, json, re, time
H={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36'}
out={'run':time.strftime('%F %T')}
def save(): json.dump(out,open('etf/probe_out.json','w'),ensure_ascii=False,indent=1)
try:
    r=requests.get('https://finance.naver.com/api/sise/etfItemList.nhn?etfType=0',headers=H,timeout=30)
    r.encoding='euc-kr'
    L=r.json()['result']['etfItemList']
    out['naver_n']=len(L)
    keys=['액티브','소부장','HBM','반도체','코스닥150','밸류업','배당']
    out['list']=[[x['itemcode'],x['itemname'],x.get('marketSum')] for x in L if any(k in x['itemname'] for k in keys)]
except Exception as e: out['naver_err']=repr(e)[:200]
save()
code=None
for c,n,_ in out.get('list',[]):
    if 'TIME' in n and '코스닥' in n: code=c;break
code=code or '463050'
out['code']=code
tests={
 'wise':f'https://navercomp.wisereport.co.kr/v2/ETF/index.aspx?cmp_cd={code}',
 'm_naver_etfAnalysis':f'https://m.stock.naver.com/api/stock/{code}/etfAnalysis',
 'm_naver_integration':f'https://m.stock.naver.com/api/stock/{code}/integration',
}
for k,u in tests.items():
    try:
        r=requests.get(u,headers=H,timeout=30); t=r.text
        out[k]={'status':r.status_code,'len':len(t),'head':t[:1500]}
        if k=='wise':
            i=t.find('구성종목'); out[k]['snip']=t[i-200:i+3000] if i>0 else ''
    except Exception as e: out[k]='ERR '+repr(e)[:200]
    save()
try:
    r=requests.post('https://data.krx.co.kr/comm/bldAttendant/getJsonData.cmd',headers={**H,'Referer':'https://data.krx.co.kr/contents/MDC/MDI/mdiLoader/index.cmd'},
        data={'bld':'dbms/MDC/STAT/standard/MDCSTAT05001','locale':'ko_KR','isuCd':'KR7'+code+'008','trdDd':'20261127','share':'1','money':'1','csvxls_isNo':'false'},timeout=30)
    out['krx']={'status':r.status_code,'head':r.text[:800]}
except Exception as e: out['krx']='ERR '+repr(e)[:200]
save();print('done')
