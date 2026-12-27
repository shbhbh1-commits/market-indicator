# 접속 점검 8: stock.naver.com 증시자금동향 API 경로(JS 번들 검색)
import json, re, requests
out = {}
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36'}
def save(): json.dump(out, open('ind/probe_out.json', 'w'), ensure_ascii=False, indent=1)
t = requests.get('https://stock.naver.com/market/stock/kr/deposit', headers=UA, timeout=30).text
js = sorted(set(re.findall(r'(?:src|href)="([^"]+\.js)"', t)))
out['js'] = js; hits = {}
for u in js:
    if u.startswith('/'): u = 'https://stock.naver.com' + u
    try: s = requests.get(u, headers=UA, timeout=20).text
    except Exception as e: continue
    for m in re.finditer(r'[Dd]eposit|customerDeposit|investorDeposit', s):
        hits.setdefault(u, []).append(s[max(0, m.start()-250):m.start()+250])
    for m in re.finditer(r'["`](https?://[a-z.\-]*naver\.com)?(/[a-z\-]*api[A-Za-z0-9_/\-\.${}]*)', s):
        hits.setdefault('api:' + u.split('/')[-1], set()).add(m.group(0)[:150])
out['hits'] = {k: (sorted(v)[:60] if isinstance(v, set) else v[:12]) for k, v in hits.items()}
save()
for u in ('https://stock.naver.com/api/domestic/market/deposit?page=1&pageSize=20', 'https://stock.naver.com/front-api/market/deposit?page=1&pageSize=20', 'https://m.stock.naver.com/front-api/market/deposit?page=1&pageSize=20'):
    try: r = requests.get(u, headers=UA, timeout=20); out['try:' + u] = [r.status_code, r.text[:400]]
    except Exception as e: out['try:' + u] = repr(e)[:200]
    save()
