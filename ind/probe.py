# 접속 점검 5: 소비자물가 KOSIS 표 ID 변경 여부(2025=100 개편) 확인 — 짧은 타임아웃, 즉시 기록
import os, json, requests
K = os.environ.get('KOSIS_API_KEY', '').strip(); out = {}
def save(): json.dump(out, open('ind/probe_out.json', 'w'), ensure_ascii=False, indent=1)
def q(url, **p):
    try:
        r = requests.get(url, params=dict(apiKey=K, format='json', jsonVD='Y', **p), timeout=(10, 40), headers={'User-Agent': 'Mozilla/5.0'})
        try: return r.json()
        except Exception: return f'{r.status_code} {r.text[:300]}'
    except Exception as e: return repr(e)[:200]
for q_ in ('소비자물가지수', '근원물가'):
    j = q('https://kosis.kr/openapi/statisticsSearch.do', method='getList', searchNm=q_, orgId='101', resultCount='40')
    out['search:' + q_] = [{k: x.get(k) for k in ('TBL_ID', 'TBL_NM', 'STRT_PRD_DE', 'END_PRD_DE')} for x in j] if isinstance(j, list) else j; save()
for t in ('DT_1J22001', 'DT_1J22009', 'DT_1J25001', 'DT_1J25009', 'DT_1J20001'):
    j = q('https://kosis.kr/openapi/statisticsData.do', method='getMeta', type='ITM', orgId='101', tblId=t)
    out['meta:' + t] = sorted({(x['OBJ_ID'], x.get('ITM_NM', '')[:20]) for x in j})[:12] if isinstance(j, list) else j; save()
