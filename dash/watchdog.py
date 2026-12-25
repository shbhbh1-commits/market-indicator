# 수집 감시: 오늘 돌았어야 할 GitHub 수집이 안 돌았으면 다시 실행한다.
# python3 dash/watchdog.py               점검만
# python3 dash/watchdog.py --dispatch    안 돈 것을 실행 (--ahead 분: 곧 돌 것도 미리, --wait 초: 끝날 때까지 대기)
import json, os, subprocess, sys, time, datetime as dt
REPO = 'shbhbh1-commits/market-indicator'
KST = dt.timezone(dt.timedelta(hours=9))
ALL, TUE_SAT = range(7), range(1, 6)  # 월=0
# 파일, 이름, 매일 이 시각(KST)까지는 시작했어야 함, 요일
JOBS = [('kr.yml', '소부장 수출·수급', (6, 0), TUE_SAT), ('ind.yml', '산업 지표 수집', (6, 5), ALL), ('liquidity.yml', '유동성·거시 데이터', (6, 17), ALL),
        ('cyc.yml', '사이클 복기 데이터', (6, 25), range(1, 7)),
        ('hl.yml', '52주 신고가·신저가', (6, 40), TUE_SAT), ('etf.yml', '액티브 ETF 구성종목', (6, 50), TUE_SAT),
        ('bubble.yml', '버블 점수', (7, 12), ALL)]
MAX_TRY = 3

def api(path, method='GET', body=None):
    tok = os.environ.get('GITHUB_TOKEN')
    if tok:
        import requests
        r = requests.request(method, f'https://api.github.com/repos/{REPO}/{path}', json=body, timeout=30,
                             headers={'Authorization': f'Bearer {tok}', 'Accept': 'application/vnd.github+json'})
        r.raise_for_status(); return r.json() if r.text else {}
    cmd = ['gh', 'api', '-X', method, f'repos/{REPO}/{path}']
    for k, v in (body or {}).items(): cmd += ['-f', f'{k}={v}']
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if p.returncode: raise RuntimeError(p.stderr.strip()[:200] or 'gh api 실패')
    return json.loads(p.stdout) if p.stdout.strip() else {}

def due(hm, days, now):
    """now 이전의 가장 최근 예정 시각."""
    for n in range(8):
        d = (now - dt.timedelta(days=n)).replace(hour=hm[0], minute=hm[1], second=0, microsecond=0)
        if d <= now and d.weekday() in days: return d

def judge(runs, t):
    """예정 시각 t 이후 실행 기록으로 판정: ok / running / failed / missing, 시도 횟수"""
    R = [r for r in runs if dt.datetime.fromisoformat(r['created_at'].replace('Z', '+00:00')) >= t]
    if any(r['status'] == 'completed' and r['conclusion'] == 'success' for r in R): return 'ok', len(R)
    if any(r['status'] != 'completed' for r in R): return 'running', len(R)
    return ('failed' if R else 'missing'), len(R)

def check(grace=0, ahead=0):
    now = dt.datetime.now(KST) + dt.timedelta(minutes=ahead - grace); out = []
    for f, name, hm, days in JOBS:
        t = due(hm, days, now)
        st, n = judge(api(f'actions/workflows/{f}/runs?per_page=20')['workflow_runs'], t - dt.timedelta(minutes=max(ahead, 10)))
        out.append({'file': f, 'name': name, 'due': t.strftime('%m-%d %H:%M'), 'state': st, 'tries': n})
    return out

def main():
    a = sys.argv; val = lambda k: int(a[a.index(k) + 1]) if k in a else 0
    ahead, wait = val('--ahead'), val('--wait')
    L = check(ahead=ahead)
    if '--dispatch' in a:
        for x in L:
            if x['state'] in ('missing', 'failed') and x['tries'] < MAX_TRY:
                api(f"actions/workflows/{x['file']}/dispatches", 'POST', {'ref': 'main'}); print('재실행:', x['name'], '· 예정', x['due'])
        end = time.time() + wait
        while time.time() < end:
            time.sleep(20); L = check(ahead=ahead)
            if all(x['state'] == 'ok' for x in L): break
            if all(x['state'] in ('ok', 'failed') for x in L): break
    for x in L: print(x['state'], x['name'], '예정', x['due'], '시도', x['tries'])
    sys.exit(0 if all(x['state'] == 'ok' for x in L) or not wait else 1)
if __name__ == '__main__': main()
