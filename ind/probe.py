# 접속 점검 5: 소비자물가 KOSIS 표 ID 변경 여부(2025=100 개편) 확인
import sys, json; sys.path.insert(0, 'ind'); import collect as c
out = {}
for t in ('DT_1J22001', 'DT_1J22009', 'DT_1J25001', 'DT_1J25009', 'DT_1J20001', 'DT_1J20009'):
    try:
        m = c.kmeta('101', t); out[t] = {k: [n for _, n in v][:8] for k, v in m.items()}
    except Exception as e: out[t] = repr(e)[:300]
for q in ('소비자물가지수', '식료품 및 에너지제외 지수'):
    try:
        j = c.get('https://kosis.kr/openapi/statisticsSearch.do', dict(method='getList', apiKey=c.K_KOSIS, searchNm=q, orgId='101', format='json', jsonVD='Y', resultCount='40'), tries=3).json()
        out['search:' + q] = [{k: x.get(k) for k in ('TBL_ID', 'TBL_NM', 'END_PRD_DE', 'ORG_ID')} for x in j] if isinstance(j, list) else j
    except Exception as e: out['search:' + q] = repr(e)[:300]
json.dump(out, open('ind/probe_out.json', 'w'), ensure_ascii=False, indent=1)
