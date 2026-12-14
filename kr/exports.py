# v2 # 관세청 시군구별 품목별 수출 → dash/kr_exports.json  (키: 환경변수 DATA_GO_KR_KEY, GitHub Secret)
import requests,json,os,time,re,datetime as D,urllib.parse,xml.etree.ElementTree as ET
U=json.load(open('kr/universe.json'))
KEY=urllib.parse.unquote(os.environ.get('DATA_GO_KR_KEY','').strip())
API='https://apis.data.go.kr/1220000/sigunguperprlstperacrs/getSigunguPerPrlstPerAcrs'
os.makedirs('kr/exp_raw',exist_ok=True)
today=D.date.today()
def ym(d): return f'{d.year}{d.month:02d}'
def months_back(n):
    y,m=today.year,today.month
    out=[]
    for _ in range(n):
        m-=1
        if m==0: y,m=y-1,12
        out.append(f'{y}{m:02d}')
    return out[::-1]
def fetch(sido,hs,a,b):
    for t in range(5):
        try:
            r=requests.get(API,params={'serviceKey':KEY,'strtYymm':a,'endYymm':b,'HsSgn':hs,'sidoCd':sido},timeout=(15,90))
            DEBUG.setdefault(f'{sido}_{hs}',r.text[:1500])
            x=ET.fromstring(r.content)
            code=(x.findtext('.//resultCode') or x.findtext('.//returnReasonCode') or '')
            if code not in ('00','0','000'):
                return None,(code+' '+(x.findtext('.//resultMsg') or x.findtext('.//returnAuthMsg') or ''))[:120]
            rows=[{k:(it.findtext(k) or '').strip() for k in ('priodTitle','sggNm','hsSgn','expUsdAmt','expCnt','impUsdAmt')} for it in x.iter('item')]
            return rows,None
        except Exception as e:
            err=repr(e)[:120]; time.sleep(5+10*t)
    return None,err
status={'key':bool(KEY),'errors':[],'calls':0}
DEBUG={}
cache={}
if KEY:
    pairs=sorted({(U['sido'][i['sido']],h) for i in U['items'] for h in i['hs']})
    for sido,hs in pairs:
        p=f'kr/exp_raw/{sido}_{hs}.json'
        old=json.load(open(p)) if os.path.exists(p) else {}
        have={k[:6] for k in old}
        # 최초: 2022-01부터 연 단위, 이후: 최근 12개월만 재조회(정정 반영) — API 조회기간 1년 이내 제한
        spans=[]
        if not old:
            for y in range(2022,today.year+1): spans.append((f'{y}01',min(f'{y}12',months_back(1)[-1])))
        else:
            mb=months_back(12); spans=[(mb[0],mb[-1])]
        for a,b in spans:
            if a>b: continue
            rows,err=fetch(sido,hs,a,b); status['calls']+=1
            if err: status['errors'].append(f'{sido}/{hs}/{a}-{b}: {err}'); continue
            for r in rows:
                m=re.sub(r'\D','',r['priodTitle'])[:6]
                if len(m)!=6 or not r['sggNm']: continue
                try: old[f"{m}|{r['sggNm']}"]=round(float(str(r['expUsdAmt'] or 0).replace(',','')),1)  # API 단위 = 천 달러
                except Exception as e: status['errors'].append('parse '+repr(e)[:80])
            time.sleep(0.4)
        json.dump(old,open(p,'w'),ensure_ascii=False,separators=(',',':'))
        cache[(sido,hs)]=old
else:
    for f in os.listdir('kr/exp_raw'):
        s,h=f[:-5].split('_'); cache[(s,h)]=json.load(open('kr/exp_raw/'+f))
def norm(s): return re.sub(r'\s','',s)
json.dump(DEBUG,open('kr/exp_debug.json','w'),ensure_ascii=False,indent=0)
out={'generated':time.strftime('%FT%TZ',time.gmtime()),'status':status,'unit':'천달러','items':[]}
FULL={'서울':'서울특별시','부산':'부산광역시','대구':'대구광역시','인천':'인천광역시','광주':'광주광역시','대전':'대전광역시','울산':'울산광역시','세종':'세종특별자치시','경기':'경기도','충북':'충청북도','충남':'충청남도','전북':'전북특별자치도','전남':'전라남도','경북':'경상북도','경남':'경상남도'}
for it in U['items']:
    it['sido_full']=FULL[it['sido']]
    sido=U['sido'][it['sido']]; series={}; alt={}; top={}
    for k,hs in enumerate(it['hs']):
        raw=cache.get((sido,hs),{})
        ser={}
        for key,v in raw.items():
            m,s=key.split('|',1)
            sg=it['sgg'] if isinstance(it['sgg'],list) else [it['sgg']]
            if any(norm(s)==norm(it['sido_full'])+norm(x) or norm(s)==norm(x) for x in sg): ser[m]=ser.get(m,0)+v
        # 이 HS에서 같은 시도의 상위 시군구(최근 12개월) — 매핑 점검용
        ms=sorted({key[:6] for key in raw})[-12:]
        agg={}
        for key,v in raw.items():
            if key[:6] in ms: agg[key[7:]]=agg.get(key[7:],0)+v
        top[hs]=sorted(agg.items(),key=lambda x:-x[1])[:5]
        (series if k==0 else alt)[hs]=dict(sorted(ser.items()))
    hs0=it['hs'][0]; s=series.get(hs0,{})
    mon=sorted(s); last=mon[-1] if mon else None
    rec={k:it[k] for k in ('name','code','sido','hs','share','what')}; rec['sgg']=' + '.join(it['sgg']) if isinstance(it['sgg'],list) else it['sgg']
    rec.update({'series':[[m,round(s[m],1)] for m in mon],'alt':{h:[[m,round(v,1)] for m,v in a.items()] for h,a in alt.items()},'top_sgg':top})
    if last:
        y=last[:4]; py=str(int(y)-1)
        ytd=sum(v for m,v in s.items() if m[:4]==y); pytd=sum(v for m,v in s.items() if m[:4]==py and m[4:]<=last[4:])
        prev=s.get(f'{py}{last[4:]}')
        ath=max(s.values())
        rec.update({'last':last,'last_v':round(s[last],1),'yoy':round((s[last]/prev-1)*100,1) if prev else None,
            'ytd':round(ytd,1),'ytd_yoy':round((ytd/pytd-1)*100,1) if pytd else None,'is_ath':s[last]>=ath,'ath':round(ath,1),'ath_m':max(s,key=s.get),
            'ytd_by_year':{yy:round(sum(v for m,v in s.items() if m[:4]==yy and m[4:]<=last[4:]),1) for yy in sorted({m[:4] for m in s})},
            'r3':round(sum(s.get(m,0) for m in mon[-3:]),1)})
    out['items'].append(rec)
json.dump(out,open('dash/kr_exports.json','w'),ensure_ascii=False,separators=(',',':'))
print('exports',status)
