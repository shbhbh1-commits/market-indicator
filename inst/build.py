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
EVENT = r'전환사채|교환사채|\bCB\b|\bEB\b|신주인수권|주식매매계약|최대주주 변경|양수도|현물배분|조합 해산|신규 상장|상장에 따른|유상증자|합병|자기주식 소각|공동보유|대표보고자|근질권|담보|상환|인수에 따른|해산|분할'
rows = []
cut = str(dt.date.today() - dt.timedelta(days=182))
for r in hist.values():
    t = ftype(r['filer'])
    if not t or r['date'] < cut: continue
    r['ftype'] = t
    r['kind'] = '거래·이벤트' if re.search(EVENT, r.get('reason_filed') or '') or r['action'] in ('정정', '보고자 변경·기타') else '시장 매매'
    if r['action'] == '신규 5%':
        r['hold_eok'] = r.get('value_chg_eok'); r['flow_eok'] = None
    else:
        r['hold_eok'] = round((r.get('shares') or 0) * (r.get('price') or 0) / 1e8, 1) if r.get('price') else None
        r['flow_eok'] = r.get('value_chg_eok')
    x = dt.date.fromisoformat(r['date']); r['week'] = str(x - dt.timedelta(days=x.weekday()))
    rows.append(r)
rows.sort(key=lambda r: (r['date'], r['rcept_no']), reverse=True)
json.dump(sorted(rows, key=lambda r: r['rcept_no']), open(hist_p, 'w'), ensure_ascii=False, indent=0)
rs = json.load(open(os.path.join(H, 'reasons.json')))
out = []
for r in rows:
    z = rs.get(r['rcept_no'], {})
    out.append({k: r.get(k) for k in ['rcept_no', 'date', 'week', 'corp', 'code', 'mkt', 'sector', 'filer', 'ftype', 'kind', 'action', 'pct_before', 'pct_after', 'pct_chg', 'shares_chg', 'price', 'flow_eok', 'hold_eok', 'reason_filed', 'url']} |
               {'why': z.get('reason'), 'why_basis': z.get('basis'), 'why_src': z.get('src'), 'why_url': z.get('url')})
json.dump(out, open(os.path.join(D, 'inst_moves.json'), 'w'), ensure_ascii=False)
nt = json.load(open(os.path.join(H, 'notes_text.json')))
nt['n_rows'] = len(out); nt['from'] = min(r['date'] for r in out); nt['to'] = max(r['date'] for r in out)
json.dump(nt, open(os.path.join(D, 'inst_notes.json'), 'w'), ensure_ascii=False)
print('inst_moves', len(out), 'reasons', sum(1 for r in out if r['why']), nt['from'], nt['to'])
