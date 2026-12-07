# 장기 시계열(cyc/raw.json) → dash/cyc_month.json(월별 행) · dash/cyc_calc.json(사이클 계산). 과거 고점·저점 날짜는 일별 종가에서 찾고, 이번 사이클은 매번 다시 찾는다.
import json, math, datetime as dt
S=json.load(open('cyc/raw.json'))['series']
for r in json.load(open('dash/history.json')):
    if r.get('kospi') and r['date']>max(S['kospi']): S['kospi'][r['date']]=r['kospi']
D=lambda s: dt.date.fromisoformat(s)
mon=lambda a,b: round((D(b)-D(a)).days/30.44,1)
def sh(y,n):
    a=int(y[:4])*12+int(y[5:7])-1+n; return f'{a//12}-{a%12+1:02d}'
def within(k,a,b): return {d:v for d,v in S[k].items() if a<=d<=b}
def hi(k,a,b): z=within(k,a,b); d=max(z,key=z.get); return d,z[d]
def lo(k,a,b): z=within(k,a,b); d=min(z,key=z.get); return d,z[d]
END='2099'
last=lambda k: (max(S[k]),S[k][max(S[k])])
# ---- 사이클 정의: 고점·저점을 찾을 구간(과거는 고정, 마지막은 진행 중)
W={'kospi':('코스피',[('닷컴','1999-06-01','2000-03-31','2002-03-31'),('카드대란','2002-01-01','2002-12-31','2003-12-31'),('금융위기','2007-01-01','2007-12-31','2009-06-30'),('유럽 재정위기','2011-01-01','2011-12-31','2012-12-31'),('미중 무역전쟁~코로나','2017-06-01','2018-12-31','2020-06-30'),('인플레·금리 인상','2021-01-01','2021-12-31','2023-06-30'),('지금','2026-01-01',END,END)]),
   'hynix':('SK하이닉스',[('2006~08','2006-01-01','2006-12-31','2009-03-31'),('2010~11','2010-12-01','2011-06-30','2012-03-31'),('2014~16','2014-01-01','2014-12-31','2016-12-31'),('2018~19','2017-06-01','2018-09-30','2019-12-31'),('2021~22','2020-12-01','2021-09-30','2023-03-31'),('2024~25','2024-01-01','2024-12-31','2025-05-31'),('지금','2026-01-01',END,END)]),
   'samsung':('삼성전자',[('2010~11','2010-12-01','2011-06-30','2012-03-31'),('2013~15','2012-12-01','2013-12-31','2016-01-31'),('2017~19','2017-06-01','2018-06-30','2019-12-31'),('2021~22','2020-12-01','2021-09-30','2023-03-31'),('2024~25','2024-01-01','2024-12-31','2025-05-31'),('지금','2026-01-01',END,END)]),
   'sox':('필라델피아 반도체',[('2000~02','2000-01-01','2000-12-31','2002-12-31'),('2006~08','2006-01-01','2007-12-31','2009-03-31'),('2018','2018-01-01','2018-11-30','2019-03-31'),('2021~22','2021-06-01','2022-03-31','2023-03-31'),('2024~25','2024-01-01','2024-12-31','2025-05-31'),('지금','2026-01-01',END,END)])}
cyc,over=[],[]
for k,(nm,ws) in W.items():
    for lab,a,b,c in ws:
        pd,pv=hi(k,a,b); td,tv=lo(k,pd,c); cur=lab=='지금'
        rec=next((d for d in sorted(S[k]) if d>td and S[k][d]>pv),None)
        l=last(k)
        cyc.append(dict(key=f'{k}:{lab}',asset=nm,k=k,cycle=lab,peak=pd,trough=td,fall=round((tv/pv-1)*100,1),down_m=mon(pd,td),recover=rec,recover_m=mon(pd,rec) if rec else None,now=cur,since_m=mon(pd,l[0]) if cur else None,now_fall=round((l[1]/pv-1)*100,1) if cur else None,peak_v=pv,trough_v=tv))
        for w in range(0,131):
            t=(D(pd)+dt.timedelta(days=7*w)).isoformat()
            if t>l[0] and w: break
            z=[d for d in S[k] if t>=d>=(D(t)-dt.timedelta(days=12)).isoformat()]
            if z: over.append(dict(k=k,cycle=lab,w=w,m=round(w*7/30.44,2),v=round(S[k][max(z)]/pv*100,1)))
# ---- 금리 사이클과 코스피(한은은 기준금리 변경 목록, 연준은 목표금리)
R=[('한국은행','2005~08','2005-10-11','2008-08-07',5.25,'2008-10-09','2007-06-01','2009-06-30'),('한국은행','2010~11','2010-07-09','2011-06-10',3.25,'2012-07-12','2011-01-01','2012-12-31'),('한국은행','2017~18','2017-11-30','2018-11-30',1.75,'2019-07-18','2018-01-01','2019-12-31'),('한국은행','2021~23','2021-08-26','2023-01-13',3.50,'2024-10-11','2021-01-01','2023-12-31'),
   ('연준','1999~00','1999-06-30','2000-05-16',6.50,'2001-01-03','1999-12-01','2002-01-31'),('연준','2004~06','2004-06-30','2006-06-29',5.25,'2007-09-18','2007-06-01','2009-06-30'),('연준','2015~18','2015-12-16','2018-12-19',2.50,'2019-07-31','2018-01-01','2019-12-31'),('연준','2022~23','2022-03-16','2023-07-26',5.50,'2024-09-18','2021-01-01','2023-12-31')]
def at(k,d):
    z=[x for x in S[k] if x<=d]; return S[k][max(z)]
rate=[]
for bank,lab,f,l,pk,cut,a,c in R:
    pd,pv=hi('kospi',a,c if lab not in('2021~23','2022~23') else '2021-12-31'); td,tv=lo('kospi',pd,c)
    y1=(D(l)+dt.timedelta(days=365)).isoformat(); c1=(D(cut)+dt.timedelta(days=365)).isoformat()
    rate.append(dict(key=f'{bank} {lab}',bank=bank,cycle=lab,first=f,last=l,peak_rate=pk,hike_m=mon(f,l),hold_m=mon(l,cut),cut=cut,k_peak=pd,k_trough=td,k_fall=round((tv/pv-1)*100,1),trough_vs_last=mon(l,td) if td>=l else -mon(td,l),trough_vs_cut=mon(cut,td) if td>=cut else -mon(td,cut),ret_last=round((at('kospi',y1)/at('kospi',l)-1)*100,1),ret_cut=round((at('kospi',c1)/at('kospi',cut)-1)*100,1)))
# ---- 소부장 바통터치: 각 종목 고점이 하이닉스 고점보다 몇 달 뒤였나
NM=dict(samsung='삼성전자',hanmi='한미반도체',wonik='원익IPS',jusung='주성엔지니어링',leeno='리노공업',park='파크시스템스',hana='하나머티리얼즈')
hand=[]
for lab,a,b in [('2017~18','2017-01-01','2018-12-31'),('2021~22','2020-06-01','2022-06-30'),('2024','2024-01-01','2024-12-31'),('2026','2026-01-01',END)]:
    hd,_=hi('hynix',a,b)
    for k,n in NM.items():
        z=within(k,a,b)
        if not z or min(S[k])>(dt.date.fromisoformat(a)+dt.timedelta(days=120)).isoformat(): continue
        d,v=hi(k,a,b); hand.append(dict(key=f'{lab}:{n}',cycle=lab,name=n,peak=d,hynix=hd,gap=mon(hd,d) if d>=hd else -mon(d,hd),now=round((last(k)[1]/v-1)*100) if lab=='2026' else None))
# ---- 월별: 수출·코스피·코스닥·반도체
me=lambda k:{d[:7]:S[k][d] for d in sorted(S[k])}
X={d[:7]:v/1e8 for d,v in S['exp_oecd'].items()}; N=json.load(open('ind/news_data.json')); xm=max(X)
for d,v in N['exp_total']['levels']['수출액'].items():
    if d>xm: X[d]=v
H={d:v/100 for d,v in S['exp_hs8542'].items()}   # 억달러
K,Q,HX=me('kospi'),me('kosdaq'),me('hynix')
def y3(s):
    o={}
    for d in s:
        a=[s.get(sh(d,-i)) for i in range(3)]; b=[s.get(sh(d,-12-i)) for i in range(3)]
        if None not in a+b: o[d]=(sum(a)/sum(b)-1)*100
    return o
yo=lambda s:{d:(v/s[sh(d,-12)]-1)*100 for d,v in s.items() if s.get(sh(d,-12))}
cm=max(K); LAST=last('kospi')[0]
ttm={d:sum(X[sh(d,-i)] for i in range(12)) for d in X if all(sh(d,-i) in X for i in range(12))}
xy,hy,ky,qy=y3(X),y3(H),yo(K),yo(Q); rd=lambda v,n=1: None if v is None else round(v,n)
rat={d:K[d]/ttm[d] for d in ttm if d in K}
month=[]
d='1997-01'
while d<=cm:
    nonsemi=X[d]-H[d] if d in X and d in H else None
    month.append(dict(date=d,kospi=rd(K.get(d)),kosdaq=rd(Q.get(d)),exp=rd(X.get(d)),semi=rd(H.get(d)),semi_share=rd(H[d]/X[d]*100) if nonsemi is not None else None,exp_yoy3=rd(xy.get(d)),semi_yoy3=rd(hy.get(d)),kospi_yoy=rd(ky.get(d)),kosdaq_yoy=rd(qy.get(d)),exp12=rd(ttm.get(d),0),ratio=rd(rat.get(d),3)))
    d=sh(d,1)
def cor(a,b,lag,f,t='2099'):
    z=[(v,b[sh(x,lag)]) for x,v in a.items() if sh(x,lag) in b and f<=x<t]; n=len(z); mx=sum(p for p,_ in z)/n; my=sum(q for _,q in z)/n
    return round(sum((p-mx)*(q-my) for p,q in z)/math.sqrt(sum((p-mx)**2 for p,_ in z)*sum((q-my)**2 for _,q in z)),2)
ky={d:v for d,v in ky.items() if d<=max(X)}
lag=[dict(lag=l,full=cor(ky,xy,l,'1998'),old=cor(ky,xy,l,'1998','2025-01'),semi=cor(ky,hy,l,'2001'),kosdaq=cor(qy,xy,l,'2002')) for l in range(-6,13)]
bl=max(lag,key=lambda r:r['old'])
logv=lambda s:{d:math.log(v) for d,v in s.items()}
hist=sorted(v for d,v in rat.items() if '2000-01'<=d<='2025-12'); q=lambda p: hist[int(p*(len(hist)-1))]
xl=max(ttm); lx=X[max(X)]
def base(m): return round((lx/X[sh(max(X),m-12)]-1)*100) if m<=12 else 0
kc=last('kospi')[1]
past=lambda k:[c for c in cyc if c['k']==k and not c['now']]
med=lambda a:sorted(a)[len(a)//2] if len(a)%2 else round(sum(sorted(a)[len(a)//2-1:len(a)//2+1])/2,1)
cn={c['k']:c for c in cyc if c['now']}
def addm(d,m): return (D(d)+dt.timedelta(days=30.44*m)).strftime('%Y-%m')
wait=[]
for k in W:
    p=[c['down_m'] for c in past(k)]; r=[c['recover_m'] for c in past(k) if c['recover_m']]; pk=cn[k]['peak']
    wait.append(dict(key=k,asset=W[k][0],peak=pk,since=cn[k]['since_m'],low=cn[k]['trough'],now_fall=cn[k]['now_fall'],max_fall=cn[k]['fall'],n=len(p),short=min(p),mid=med(p),long=max(p),d_short=addm(pk,min(p)),d_mid=addm(pk,med(p)),d_long=addm(pk,max(p)),rec_mid=med(r) if r else None,d_rec=addm(pk,med(r)) if r else None,med_fall=med([c['fall'] for c in past(k)])))
calc=dict(generated=dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),kospi_date=LAST,kospi=kc,exp_month=max(X),exp_last=lx,exp_yoy=round((lx/X[sh(max(X),-12)]-1)*100,1),semi_month=max(H),semi_last=round(H[max(H)],1),cycles=cyc,rates=rate,hand=hand,lag=lag,best=bl,lag0=next(r for r in lag if r['lag']==0),level_cor=cor(logv({d:K[d] for d in ttm if d in K}),logv(ttm),0,'1997'),level_cor_kq=cor(logv({d:Q[d] for d in ttm if d in Q}),logv(ttm),0,'2000'),
 ratio=dict(now=round(kc/ttm[xl],3),month=xl,exp12=round(ttm[xl]),lo=round(q(.1),3),mid=round(q(.5),3),hi=round(q(.9),3),k_lo=round(q(.1)*ttm[xl],-1),k_mid=round(q(.5)*ttm[xl],-1),k_hi=round(q(.9)*ttm[xl],-1),peak=round(rat.get('2026-06',0),3),trough22=round(rat.get('2022-09',0),3),peak21=round(rat.get('2021-06',0),3),peak07=round(rat.get('2007-10',0),3)),
 base=[dict(month=sh(max(X),m),yoy=base(m)) for m in (1,3,6,9,12)],wait=wait)
json.dump(month,open('dash/cyc_month.json','w'),ensure_ascii=False,separators=(',',':'))
json.dump(over,open('dash/cyc_over.json','w'),ensure_ascii=False,separators=(',',':'))
json.dump(calc,open('dash/cyc_calc.json','w'),ensure_ascii=False,separators=(',',':'))
print('ok',LAST,kc,max(X),len(month),len(over))
