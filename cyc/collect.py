# 사이클 복기 탭용 장기 시계열 → cyc/raw.json (GitHub Actions). 키는 기록하지 않는다.
import os, re, json, time, datetime as dt, requests
UA={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36'}
FK=os.environ.get('FRED_API_KEY','').strip(); DK=os.environ.get('DATA_GO_KR_KEY','').strip(); KK=os.environ.get('KOSIS_API_KEY','').strip()
T=dt.date.today(); P='cyc/raw.json'; C='cyc/customs.json'   # raw.json(일별 3MB)은 저장소에 올리지 않고, 다시 받기 느린 관세청 자료만 보관
old={'series':json.load(open(C))} if os.path.exists(C) else {}
out={'series':dict(old.get('series',{})),'log':{}}
def get(u,p=None,tries=3,t=(15,90)):
    e=None
    for a in range(tries):
        try:
            r=requests.get(u,params=p,headers=UA,timeout=t); r.raise_for_status(); return r
        except Exception as x: e=x; time.sleep(3+4*a)
    raise RuntimeError(re.sub(r'(apiKey|serviceKey|api_key)=[^&\s]+',r'\1=***',str(e))[:160])
def run(k,f):
    try:
        s=f()
        if not s: raise RuntimeError('0건')
        out['series'][k]=s; out['log'][k]=f'OK {len(s)} {min(s)}~{max(s)}'
    except Exception as e: out['log'][k]='실패(직전 값 유지): '+re.sub(r'(apiKey|serviceKey|api_key)=[^&\s]+',r'\1=***',str(e))[:160]
    print(k,out['log'][k],flush=True)
def yh(sym):
    def f():
        j=get(f'https://query1.finance.yahoo.com/v8/finance/chart/{sym}',dict(period1=0,period2=int(time.time()),interval='1d')).json()['chart']['result'][0]
        off=j['meta'].get('gmtoffset',0); s={}
        for t,c in zip(j['timestamp'],j['indicators']['quote'][0]['close']):
            if c: s[(dt.datetime(1970,1,1)+dt.timedelta(seconds=t+off)).strftime('%Y-%m-%d')]=round(c,2)
        return s
    return f
def fred(sid):
    def f():
        o=get('https://api.stlouisfed.org/fred/series/observations',dict(series_id=sid,api_key=FK,file_type='json',observation_start='1990-01-01')).json()['observations']
        return {x['date']:float(x['value']) for x in o if x['value'] not in('.','')}
    return f
def customs(hs,y0=2000):
    # 관세청 품목별(12개월 단위). 지난 연도는 저장분을 재사용하고 최근 2개년만 다시 받는다.
    key='exp_hs'+hs
    def f():
        s=dict(old.get('series',{}).get(key,{})); bad=[]
        for y in range(y0,T.year+1):
            if y<T.year-1 and sum(k.startswith(str(y)) for k in s)==12: continue
            try:
                r=get('https://apis.data.go.kr/1220000/nitemtrade/getNitemtradeList',dict(serviceKey=DK,strtYymm=f'{y}01',endYymm=f'{y}12' if y<T.year else T.strftime('%Y%m'),cntyCd='',hsSgn=hs),t=(20,180)); time.sleep(.6)
                c=re.search(r'<resultCode>(\d+)<',r.text)
                if c and c.group(1) not in('00','0'): raise RuntimeError(r.text[:150])
                it=[dict(re.findall(r'<(\w+)>([^<]*)</\1>',x)) for x in re.findall(r'<item>(.*?)</item>',r.text,re.S)]
                it=[x for x in it if x.get('year','총계')!='총계' and x.get('hsCd','-')!='-']
                cs={x['hsCd'] for x in it}; leaf={c for c in cs if not any(o!=c and o.startswith(c) for o in cs)}
                m={}
                for x in it:
                    if x['hsCd'] in leaf:
                        d=re.sub(r'\D','',x['year']); d=f'{d[:4]}-{d[4:6]}'; m[d]=m.get(d,0)+float(x.get('expDlr') or 0)
                s.update({d:round(v/1e6,1) for d,v in m.items()})
            except Exception as e: bad.append(f'{y}:{str(e)[:60]}')
            if len(bad)>=3: break
        if bad: print(key,'일부 실패',bad)
        return dict(sorted(s.items()))
    return key,f
for k,s in [('kospi','%5EKS11'),('kosdaq','%5EKQ11'),('sox','%5ESOX'),('samsung','005930.KS'),('hynix','000660.KS'),('micron','MU'),('hanmi','042700.KS'),('wonik','240810.KQ'),('jusung','036930.KQ'),('leeno','058470.KQ'),('park','140860.KQ'),('hana','166090.KQ'),('amat','AMAT'),('lrcx','LRCX'),('asml','ASML'),('spx','%5EGSPC'),('ndx','%5ENDX')]: run(k,yh(s))
# 한국 총수출(달러, 계절조정 없음 우선), 미국 금리, 한국 금리
for k,s in [('exp_oecd','XTEXVA01KRM667N'),('exp_oecd_sa','XTEXVA01KRM667S'),('fedfunds','DFEDTARU'),('fedfunds_old','DFEDTAR'),('us2y','DGS2'),('us10y','DGS10'),('kr10y','IRLTLT01KRM156N'),('kr3m','IR3TIB01KRM156N'),('krcall','IRSTCI01KRM156N'),('usdkrw','EXKOUS')]: run(k,fred(s))
for hs in ['8542','854232','8541']:
    k,f=customs(hs); run(k,f)
out['generated']=dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
json.dump(out,open(P,'w'),ensure_ascii=False,separators=(',',':'))
json.dump({k:v for k,v in out['series'].items() if k.startswith('exp_hs')},open(C,'w'),separators=(',',':'))
json.dump({'generated':out['generated'],'log':out['log']},open('cyc/log.json','w'),ensure_ascii=False,indent=1)
