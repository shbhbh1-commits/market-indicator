# 접속 점검 5: 소비자물가 KOSIS 표 ID 변경 여부(2025=100 개편) 확인 — 짧은 타임아웃, 즉시 기록
import os, json, requests
K = os.environ.get('KOSIS_API_KEY', '').strip(); out = {}
import re
def save(): json.dump(json.loads(re.sub(r'apiKey=[^&"\\s]+', 'apiKey=***', json.dumps(out, ensure_ascii=False))), open('ind/probe_out.json', 'w'), ensure_ascii=False, indent=1)
def q(url, **p):
    try:
        r = requests.get(url, params=dict(apiKey=K, format='json', jsonVD='Y', **p), timeout=(20, 60), headers={'User-Agent': 'Mozilla/5.0'})
        try: return r.json()
        except Exception: return f'{r.status_code} {r.text[:300]}'
    except Exception as e: return type(e).__name__
for t in ('DT_1M25001', 'DT_1M25009'):
    j = q('https://kosis.kr/openapi/statisticsData.do', method='getMeta', type='ITM', orgId='101', tblId=t)
    if isinstance(j, list):
        d = {}
        for x in j: d.setdefault(x['OBJ_ID'], []).append(x.get('ITM_NM', ''))
        out['meta:' + t] = {k: v[:10] for k, v in d.items()}
    else: out['meta:' + t] = j
    save()
import sys; sys.path.insert(0, 'ind'); import collect as c
for nm, f in c.SRC['cpi'] if hasattr(c, 'SRC') and 'cpi' in getattr(c, 'SRC', {}) else []:
    pass
for nm, a in (('총지수', ('DT_1M25001', '소비자물가지수', ['전국', '총지수'])), ('근원', ('DT_1M25009', '소비자물가지수', ['식료품및에너지제외지수'])), ('식료품', ('DT_1M25001', '소비자물가지수', ['전국', '식료품']))):
    try: s, u = c.kosis('101', *a); out['run:' + nm] = [u, len(s), list(s.items())[-3:]]
    except Exception as e: out['run:' + nm] = repr(e)[:300]
    save()
