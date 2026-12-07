# 화면(대시보드)이 저장소보다 오래된 데이터셋을 찾는다.
# 사용: python3 dash/sync_check.py <ArtifactData list out_dir>/datasets   → 한 줄에 하나씩 출력, 없으면 '모두 최신'
import datetime as dt, glob, json, os, subprocess, sys
SKIP = {'links', 'cycle', 'etf_moves', 'etf_notes'}  # 고정 자료·다른 예약 작업이 주간으로 올리는 자료
n = 0
for p in sorted(glob.glob(os.path.join(sys.argv[1], '*.json'))):
    i = os.path.basename(p)[:-5]
    if i in SKIP: continue
    d = json.load(open(p)); d = d.get('data', d)
    # 저장소를 새로 만든 첫 커밋은 빼고 본다
    c = subprocess.run(['git', 'log', '-1', '--min-parents=1', '--format=%ct', '--', f'dash/{i}.json'], capture_output=True, text=True).stdout.strip()
    at = dt.datetime.fromisoformat(d['updated']['at'].replace('Z', '+00:00')).timestamp()
    if c and int(c) > at: n += 1; print(i)
if not n: print('모두 최신')
