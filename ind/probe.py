# 접속 점검 4: 오피넷 정제마진 계산 시험
import sys, json; sys.path.insert(0, 'ind'); import collect as c
out = {}
try:
    for k in ('복합', '경유(0.001%)', '휘발유(92RON)'):
        m, u = c.margin(k); out[k] = [len(m), u, list(m.items())[:2], list(m.items())[-16:]]
except Exception as e: out['err'] = repr(e)[:500]
if c._OPI: out['raw'] = [list(x.items())[-2:] for x in c._OPI]
json.dump(out, open('ind/probe_out.json', 'w'), ensure_ascii=False, indent=1)
