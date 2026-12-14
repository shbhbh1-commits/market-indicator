# raw_*.json + hl/reasons.json(Claude가 쓰는 사유·해설) → dash/hl_*.json
import json, os, math
def clean(o):
    if isinstance(o, float) and not math.isfinite(o): return None
    if isinstance(o, dict): return {k: clean(v) for k, v in o.items()}
    if isinstance(o, list): return [clean(v) for v in o]
    return o
_dump = json.dump
def _safe(o, f, **kw): _dump(clean(o), f, allow_nan=False, **kw)
json.dump = _safe
R = json.load(open('hl/reasons.json')) if os.path.exists('hl/reasons.json') else {}
ev = R.get('events', {}); mv = R.get('movers', {}); sec = R.get('sectors', {})
def load(n): return json.load(open(f'hl/raw_{n}.json'))
E = load('hl_events')
for r in E: r['reason'] = ev.get(f"{r['mkt']}:{r['code']}", {}).get('reason', '') if isinstance(ev.get(f"{r['mkt']}:{r['code']}"), dict) else ev.get(f"{r['mkt']}:{r['code']}", '')
E.sort(key=lambda r: (r['mkt'], r['type'], -(r['mcap'] or 0) if r['mkt'] == 'KR' else 0, r['bucket']))
M = load('hl_movers')
for r in M: r['reason'] = mv.get(f"{r['date']}:{r['mkt']}:{r['code']}", '')
S = load('hl_sectors')
for r in S: r['note'] = sec.get(f"{r['mkt']}:{r['bucket']}", '')
meta = json.load(open('hl/raw_meta.json'))
notes = {k: v for k, v in R.items() if k not in ('events', 'movers', 'sectors')}
notes['generated'] = meta['generated']; notes['week'] = meta['week']; notes['universe'] = meta['universe']
json.dump(E, open('dash/hl_events.json', 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump(M, open('dash/hl_movers.json', 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump(S, open('dash/hl_sectors.json', 'w'), ensure_ascii=False, separators=(',', ':'))
for n in ('hl_weekly', 'hl_couple', 'hl_lead'):
    json.dump(load(n), open(f'dash/{n}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump(notes, open('dash/hl_notes.json', 'w'), ensure_ascii=False, indent=1)
print('merged', len(E), 'events', len(M), 'movers', '사유', sum(bool(r['reason']) for r in E), '/', len(E))
