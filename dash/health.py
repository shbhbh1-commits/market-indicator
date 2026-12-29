# 대시보드 데이터 건강 점검 → dash/health.json (수집 실패·갱신 지연을 한 곳에 모은다)
import json, os, re, datetime as dt, requests
KST = dt.timezone(dt.timedelta(hours=9)); NOW = dt.datetime.now(KST); TODAY = NOW.date()
issues, ok = [], []
def bdays(d):
    n, x = 0, d
    while x < TODAY:
        x += dt.timedelta(days=1)
        if x.weekday() < 5: n += 1
    return n
def _bad_const(c): raise ValueError(f'JSON 규격 밖 값 {c} (대시보드가 이 파일을 못 읽음)')
def load(p):
    try: return json.load(open(p), parse_constant=_bad_const)
    except Exception as e: issues.append({'level': '심각', 'where': p, 'what': f'파일 읽기 실패: {e}'}); return None
# 대시보드에 올라가는 dash/*.json 전부: 브라우저는 Infinity·NaN 이 든 JSON 을 못 읽는다(2026-12-15 hl_events 사고)
import glob as _g
for _p in sorted(_g.glob('dash/*.json')):
    try: json.load(open(_p), parse_constant=_bad_const)
    except Exception as _e: issues.append({'level': '심각', 'where': _p, 'what': f'대시보드 로드 불가: {_e}'[:160]})
def maxdate(obj):
    ds = re.findall(r'20\d\d-\d\d-\d\d', json.dumps(obj, ensure_ascii=False)); return dt.date.fromisoformat(max(ds)) if ds else None
# 1) 유동성·거시
L = load('dash/liq_summary.json') or []
for r in (L if isinstance(L, list) else []):
    st = str(r.get('status', ''))
    if st != '정상 수집' or r.get('fresh') in (False, 'false'):
        issues.append({'level': '경고', 'where': '유동성·거시 · ' + r.get('title', r['id']), 'what': f"{st} (기준일 {r.get('asof')})"})
ok.append(f"유동성·거시 {len(L)}개 지표 점검")
# 2) 산업 지표
I = load('dash/ind_summary.json') or []
for r in I:
    st = str(r.get('status', ''))
    if st in ('수집 실패', '일부 실패', '준비 중'):
        issues.append({'level': '경고' if st != '준비 중' else '정보', 'where': '산업 지표 · ' + r['name'], 'what': f"{st} {str(r.get('error') or '')[:80]}"})
# 3) 일별 파일 신선도 (영업일 기준)
for f, lim, nm in [('summary', 2, '시장 지표 요약'), ('history', 2, 'VIX·지수 이력'), ('vixts', 2, 'VIX 기간구조'), ('news', 2, '데일리 뉴스'), ('gurus', 4, '대가 발언'),
                   ('brief', 2, '오늘의 해설'), ('stoic', 2, '아침의 스토아'), ('etf_moves', 3, '펀드 포트 감지'), ('fg_osc', 2, '피어앤그리드 오실레이터'), ('kr_flows', 2, '소부장 수급'), ('hl_movers', 2, '신고가·신저가·전일 강약세')]:
    d = load(f'dash/{f}.json')
    if d is None: continue
    m = maxdate(d)
    if f == 'kr_flows':
        ds = [s['last']['d'] for s in d.get('stocks', []) if s.get('last')]; m = dt.datetime.strptime(max(ds), '%Y%m%d').date() if ds else None
    if m is None or bdays(m) > lim: issues.append({'level': '경고', 'where': nm, 'what': f'최근 자료 {m} — 영업일 {bdays(m) if m else "?"}일 지연'})
    else: ok.append(f'{nm} {m}')
C_ = load('dash/cycle.json')
if C_:
    a = dt.date.fromisoformat(C_.get('asof', '2000-01-01'))
    if (TODAY - a).days > 9: issues.append({'level': '경고', 'where': '지금은 어디쯤인가', 'what': f'기준일 {a} — 주간 갱신이 {(TODAY - a).days}일 밀림'})
    else: ok.append(f'지금은 어디쯤인가 {a}')
N_ = load('dash/hl_notes.json')
if N_ and N_.get('week', {}).get('KR') and N_.get('written', '') < N_['week']['KR'][1] and TODAY.weekday() == 6:
    issues.append({'level': '경고', 'where': '신고가·신저가 사유', 'what': f"이번 주 사유·해설 미작성(마지막 {N_.get('written')})"})
Y = load('dash/cyc_calc.json')
if Y:
    a = dt.date.fromisoformat(Y['kospi_date'])
    if bdays(a) > 4: issues.append({'level': '경고', 'where': '반도체 사이클 복기', 'what': f'주가 기준일 {a} — 영업일 {bdays(a)}일 지연'})
    else: ok.append(f"반도체 사이클 복기 {a}")
Z = load('dash/semi_notes.json')
if Z and (TODAY - dt.date.fromisoformat(Z['asof'])).days > 9: issues.append({'level': '경고', 'where': '반도체 사이클 해설', 'what': f"기준일 {Z['asof']} — 주간 갱신 밀림"})
F = load('dash/fg_osc.json')
if F:
    for m in F.get('markets', []):
        if m.get('error'): issues.append({'level': '경고', 'where': '피어앤그리드 · ' + m['name'], 'what': m['error']})
# 4) 수출(관세청): 매월 20일 이후엔 전월분이 있어야 한다
E_ = load('dash/kr_exports.json')
if E_:
    for e in (E_.get('status') or {}).get('errors', [])[:5]: issues.append({'level': '경고', 'where': '소부장 수출', 'what': e})
    last = max([i.get('last') or '' for i in E_.get('items', [])] or [''])
    pm = (TODAY.replace(day=1) - dt.timedelta(days=1)).strftime('%Y%m')
    if TODAY.day >= 20 and last < pm: issues.append({'level': '경고', 'where': '소부장 수출', 'what': f'최근 {last} — {pm}분이 아직 없음(관세청 15일경 공표)'})
    else: ok.append(f'소부장 수출 최근 {last}')
# 5) GitHub Actions 최근 실행 실패
try:
    runs = requests.get('https://api.github.com/repos/shbhbh1-commits/market-indicator/actions/runs?per_page=50', timeout=30).json()['workflow_runs']
    seen = set(); KO = {'failure': '실패', 'cancelled': '취소(시간 초과 등)', 'timed_out': '시간 초과', 'startup_failure': '시작 실패'}
    for r in runs:
        if r['name'] in seen or r['name'].startswith('probe') or 'probe' in r['name']: continue
        if r['status'] != 'completed': continue  # 진행 중이면 직전 완료분으로 판정
        seen.add(r['name'])
        if r['conclusion'] in KO: issues.append({'level': '심각', 'where': 'GitHub 수집 · ' + r['name'], 'what': f"최근 실행 {KO[r['conclusion']]} {r['created_at'][:16]}"})
except Exception as e:
    issues.append({'level': '정보', 'where': 'GitHub Actions 조회', 'what': str(e)[:100]})
# 6) 오늘 돌았어야 할 수집이 안 돈 경우
try:
    import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import watchdog
    W = watchdog.check(grace=20)
    for w in W:
        if w['state'] in ('missing', 'failed'): issues.append({'level': '심각', 'where': 'GitHub 수집 · ' + w['name'], 'what': f"{w['due']} 예정 수집이 {'안 돎' if w['state'] == 'missing' else '실패'}"})
    ok.append(f"예정 수집 {sum(w['state'] in ('ok', 'running') for w in W)}/{len(W)}개 실행 확인")
except Exception as e:
    issues.append({'level': '경고', 'where': '예정 수집 확인', 'what': f'확인 실패: {e}'[:120]})
# 6-2) 정제마진·폐골판지(자동 수집) 값이 오래됨
for r in I:
    lim = {'refining_margin': 10, 'oldpaper': 120}.get(r['id']); a = r.get('asof')
    if lim and a and r.get('src') != 'news' and (TODAY - dt.date.fromisoformat(a if len(a) == 10 else a + '-01')).days > lim: issues.append({'level': '경고', 'where': '산업 지표 · ' + r['name'], 'what': f'최근 값 {a}'})
# 7) 보도 기반 산업 지표: 발표일이 지났거나 값이 오래됨
for r in I:
    if r.get('src') != 'news': continue
    nm = '산업 지표 · ' + r['name']; nr, a = r.get('next_release'), r.get('asof')
    if not a: issues.append({'level': '정보', 'where': nm, 'what': '수집된 값 없음'}); continue
    age = (TODAY - dt.date.fromisoformat(a if len(a) == 10 else a + '-01')).days
    if nr and (TODAY - dt.date.fromisoformat(nr)).days > 3: issues.append({'level': '경고', 'where': nm, 'what': f'발표 예정일 {nr} 지남(값 {a})'})
    elif age > (30 if len(a) == 10 else 485 if '연간' in (r.get('basis') or '') else 120): issues.append({'level': '경고', 'where': nm, 'what': f'최근 값 {a} — {age}일 전'})
out = {'checked_at': NOW.strftime('%Y-%m-%d %H:%M KST'), 'n_issues': len([i for i in issues if i['level'] != '정보']), 'issues': issues, 'ok': ok}
json.dump(out, open('dash/health.json', 'w'), ensure_ascii=False, indent=1)
print(out['n_issues'], 'issues'); [print(' ', i) for i in issues]
