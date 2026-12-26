"""inst/hist.json(누적) + 새 수집분 → dash/inst_moves.json(행), dash/inst_notes.json(해설).
사용: python3 inst/build.py [새 수집 json ...]"""
import json, os, sys, re, datetime as dt
H = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(H, '..', 'dash')
hist_p = os.path.join(H, 'hist.json')
hist = {r['rcept_no']: r for r in (json.load(open(hist_p)) if os.path.exists(hist_p) else [])}
sys.path.insert(0, H)
os.environ.setdefault('DART_API_KEY', 'unused')
from collect import ftype  # 분류 규칙을 한곳에서
for p in sys.argv[1:]:
    for r in json.load(open(p))['rows']:
        hist[r['rcept_no']] = r
CC = json.load(open(os.path.join(H, 'corp_cache.json'))) if os.path.exists(os.path.join(H, 'corp_cache.json')) else {}
IND = {v.get('stock'): v.get('induty') for v in CC.values() if isinstance(v, dict)}
EVENT = r'유상신주|특관자|신규상장|상장|콜옵션|풋옵션|발행주식 총수|발행주식총수|특별관계자|유상증자|무상증자|감자|사채|전환|교환|신주인수권|주식매수선택권|보호예수|대차|질권|인수합병|전환사채|교환사채|\bCB\b|\bEB\b|신주인수권|주식매매계약|최대주주 변경|양수도|현물배분|조합 해산|신규 상장|상장에 따른|유상증자|합병|자기주식 소각|공동보유|대표보고자|근질권|담보|상환|인수에 따른|해산|분할'
rows = []
cut = str(dt.date.today() - dt.timedelta(days=182))
for r in hist.values():
    t = ftype(r['filer'])
    if not t or r['date'] < cut: continue
    r['ftype'] = t
    from collect import sector as _sec
    if r.get('corp'): r['sector'] = _sec((CC.get(r.get('corp_code') or '') or {}).get('induty') or IND.get(r.get('code')), r['corp'])
    r['kind'] = '거래·이벤트' if re.search(EVENT, r.get('reason_filed') or '') or r['action'] in ('정정', '보고자 변경·기타') else '시장 매매'
    if r['action'] == '신규 5%':
        r['hold_eok'] = r.get('value_chg_eok'); r['flow_eok'] = None
    else:
        r['hold_eok'] = round((r.get('shares') or 0) * (r.get('price') or 0) / 1e8, 1) if r.get('price') else None
        r['flow_eok'] = r.get('value_chg_eok')
    x = dt.date.fromisoformat(r['date']); r['week'] = str(x - dt.timedelta(days=x.weekday()))
    rows.append(r)
rows.sort(key=lambda r: (r['date'], r['rcept_no']), reverse=True)
RS = json.load(open(os.path.join(H, 'reasons.json')))
MAIN = ('국민연금', '연기금·공제회', '국내 운용사', '외국계', '증권·보험·은행')
def keep(r):
    if (RS.get(r['rcept_no']) or {}).get('event'): return False  # reasons.json에서 이벤트성으로 확인된 보고(유상증자 배정 등)
    if r['kind'] != '시장 매매' or r['ftype'] not in MAIN: return False
    if r.get('sector') == '스팩': return False
    if r['action'] == '신규 5%': return True
    return r['action'] in ('증가', '감소', '5% 미만 이탈') and r.get('pct_chg') is not None and abs(r['pct_chg']) >= 1.0
json.dump(sorted(rows, key=lambda r: r['rcept_no']), open(hist_p, 'w'), ensure_ascii=False, indent=0)
import urllib.request
PX = {}
def series(code, mkt):
    suf = {'코스피': '.KS', '코스닥': '.KQ'}.get(mkt)
    if not code or not suf: return None
    if code in PX: return PX[code]
    try:
        u = f'https://query1.finance.yahoo.com/v8/finance/chart/{code}{suf}?range=2y&interval=1d'
        r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=20))['chart']['result'][0]
        PX[code] = [(dt.datetime.fromtimestamp(a, dt.timezone.utc).date().isoformat(), c) for a, c in zip(r['timestamp'], r['indicators']['quote'][0]['close']) if c]
    except Exception:
        PX[code] = None
    return PX[code]
def ctx(r):
    s = series(r.get('code'), r.get('mkt'))
    if not s: return None, None
    past = [c for d, c in s if d <= r['date']]
    if len(past) < 25: return None, None
    hi = max(past[-250:]); now = past[-1]
    return round((now / past[-21] - 1) * 100, 1), round((now / hi - 1) * 100, 1)
rs = json.load(open(os.path.join(H, 'reasons.json')))
nt0 = json.load(open(os.path.join(H, 'notes_text.json')))
try: OLD = {x['rcept_no']: x for x in json.load(open(os.path.join(D, 'inst_moves.json')))}
except Exception: OLD = {}
out = []
for r in [x for x in rows if keep(x)]:
    z = rs.get(r['rcept_no'], {})
    r['ret_1m'], r['off_high'] = ctx(r) if r['date'] >= nt0.get('ctx_from', '2026-10-01') else (None, None)
    if r['ret_1m'] is None and OLD.get(r['rcept_no'], {}).get('ret_1m') is not None:  # 시세 조회 실패(429 등) 시 직전 값 유지
        r['ret_1m'], r['off_high'] = OLD[r['rcept_no']]['ret_1m'], OLD[r['rcept_no']]['off_high']
    out.append({k: r.get(k) for k in ['rcept_no', 'date', 'week', 'corp', 'code', 'mkt', 'sector', 'filer', 'ftype', 'kind', 'action', 'pct_before', 'pct_after', 'pct_chg', 'shares_chg', 'price', 'flow_eok', 'hold_eok', 'reason_filed', 'url', 'ret_1m', 'off_high']} |
               {'why': z.get('reason'), 'why_basis': z.get('basis'), 'why_src': z.get('src'), 'why_url': z.get('url')})
json.dump(out, open(os.path.join(D, 'inst_moves.json'), 'w'), ensure_ascii=False)
nt = json.load(open(os.path.join(H, 'notes_text.json')))
nt['n_rows'] = len(out); nt['from'] = min(r['date'] for r in out); nt['to'] = max(r['date'] for r in out)
json.dump(nt, open(os.path.join(D, 'inst_notes.json'), 'w'), ensure_ascii=False)
print('inst_moves', len(out), 'reasons', sum(1 for r in out if r['why']), nt['from'], nt['to'])
