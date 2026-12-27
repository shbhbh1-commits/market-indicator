# 접속 점검 9: 네이버 증시자금동향 새 API(liq.naver_deposit) 실행 확인
import json, sys, os
sys.path.insert(0, 'dash'); out = {}
try:
    import liq; df = liq.naver_deposit(); out['n'] = len(df); out['tail'] = df.tail(5).reset_index().astype(str).values.tolist(); out['head'] = df.head(2).reset_index().astype(str).values.tolist()
except Exception as e: out['err'] = repr(e)[:800]
json.dump(out, open('ind/probe_out.json', 'w'), ensure_ascii=False, indent=1)
