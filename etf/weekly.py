# 주간 포트폴리오 변화 → dash/etf_moves.json (최신 스냅샷 vs 5일 이상 이전 스냅샷)
import json, glob, os, datetime as D
S=sorted(glob.glob('etf/snap/*.json'))
snaps={os.path.basename(p)[:10]:json.load(open(p)) for p in S}
dates=sorted(snaps)
now=dates[-1]; dn=D.date.fromisoformat(now)
prev=[d for d in dates if (dn-D.date.fromisoformat(d)).days>=5]
pd=prev[-1] if prev else (dates[-2] if len(dates)>1 else None)
TAG={n:t for t,ns in json.load(open('etf/tags.json')).items() for n in ns}
F=json.load(open('etf/funds.json'))
skip=lambda n:(not n) or any(k in n for k in ['현금','예금','선물','설정','KRD','원화'])
out={'asof_now':now,'asof_prev':pd,'generated':D.datetime.utcnow().strftime('%FT%TZ'),'funds':[],'cross':[],'themes':[]}
cross={}
for g in F['groups']:
    for code,name in g['funds']:
        a=snaps[now]['funds'].get(code,{}); b=(snaps[pd]['funds'].get(code,{}) if pd else {})
        if not a.get('rows'): continue
        part=b.get('partial',False)
        A={r[0]:r for r in a['rows'] if not skip(r[0])}; B={r[0]:r for r in b.get('rows',[]) if not skip(r[0])}
        rows=[]
        for n in set(A)|set(B):
            q1,w1=(A[n][1] or 0,A[n][2] or 0) if n in A else (0,0)
            q0,w0=(B[n][1] or 0,B[n][2] or 0) if n in B else (None,None)
            if not B: j='비교없음'
            elif n not in B: j='비교불가' if part else '신규'
            elif n not in A: j='편출'
            elif q0==0 and q1>0: j='신규'
            else:
                dq=(q1-q0)/q0 if q0 else 0
                j='증가' if dq>=0.03 else ('감소' if dq<=-0.03 else '유지')
            dqp=round((q1-q0)/q0*100,1) if (q0 and n in A) else None
            dw=round(w1-w0,2) if w0 is not None else None
            rows.append({'name':n,'theme':TAG.get(n,'기타'),'q0':q0,'q1':q1,'dq':dqp,'w0':w0,'w1':w1,'dw':dw,'judge':j})
            if j in('신규','증가','감소','편출'):
                c=cross.setdefault(n,{'name':n,'theme':TAG.get(n,'기타'),'up':[],'down':[],'sum_dw':0.0})
                (c['up'] if j in('신규','증가') else c['down']).append(name); c['sum_dw']+=dw or 0
        rows.sort(key=lambda r:-(r['w1'] or 0))
        u1=(a.get('totalNav') or '');
        f={'code':code,'name':name,'group':g['g'],'issuer':a.get('issuer'),'partial_prev':part,'aum':a.get('totalNav'),'aum_prev':b.get('totalNav'),
           'n':{k:sum(1 for r in rows if r['judge']==k) for k in ['신규','증가','감소','편출']},
           'top_buys':[r['name'] for r in sorted([r for r in rows if r['judge'] in('신규','증가')],key=lambda r:-(r['dw'] or 0))[:5]],
           'top_sells':[r['name'] for r in sorted([r for r in rows if r['judge'] in('편출','감소')],key=lambda r:(r['dw'] or 0))[:5]],
           'rows':[r for r in rows if r['judge']!='유지' or (r['w1'] or 0)>=2.5][:40]}
        cw=lambda x:round(sum((r[2] or 0) for r in x.get('rows',[]) if r[0] and '현금' in r[0]),2)
        f['cash']=cw(a); f['cash_prev']=(None if part or not b else cw(b))
        f['top']=[[r[0],r[2]] for r in sorted([r for r in a['rows'] if not skip(r[0])],key=lambda r:-(r[2] or 0))[:10]]
        out['funds'].append(f)
for c in cross.values(): c['sum_dw']=round(c['sum_dw'],2); c['net']=len(c['up'])-len(c['down'])
out['cross']=sorted(cross.values(),key=lambda c:(-abs(c['net']),-abs(c['sum_dw'])))[:40]
th={}
for c in cross.values():
    t=th.setdefault(c['theme'],{'theme':c['theme'],'up':0,'down':0,'sum_dw':0.0}); t['up']+=len(c['up']); t['down']+=len(c['down']); t['sum_dw']+=c['sum_dw']
out['themes']=sorted([dict(t,sum_dw=round(t['sum_dw'],2)) for t in th.values()],key=lambda t:-t['sum_dw'])
import collections
cnt=collections.Counter(); ww=collections.defaultdict(float)
for g in F['groups']:
    if g['g'].startswith('참고'): continue
    for code,_ in g['funds']:
        for r in snaps[now]['funds'].get(code,{}).get('rows',[]):
            if not skip(r[0]) and (r[2] or 0)>=1.5: cnt[r[0]]+=1; ww[r[0]]+=r[2]
out['consensus']=[{'name':n,'theme':TAG.get(n,'기타'),'funds':k,'sum_w':round(ww[n],1)} for n,k in cnt.most_common(25)]
json.dump(out,open('dash/etf_moves.json','w'),ensure_ascii=False,indent=0)
print('etf_moves',now,'vs',pd,len(out['funds']),'funds',len(out['cross']),'cross')
