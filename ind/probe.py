# 접속 점검 6: 네이버 증시자금동향 형식 변경(Next.js) 및 금투협 FreeSIS/공공데이터 연결 확인
import json, re, requests
out = {}
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36'}
def save(): json.dump(out, open('ind/probe_out.json', 'w'), ensure_ascii=False, indent=1)
def g(name, url, n=1500, **kw):
    try:
        r = requests.get(url, headers=UA, timeout=(15, 40), **kw)
        t = r.text
        d = {'status': r.status_code, 'final': r.url, 'hist': [h.status_code for h in r.history], 'len': len(t), 'head': t[:n]}
        d['apis'] = sorted(set(re.findall(r'https?://[a-z0-9.\-]*naver\.com/[A-Za-z0-9_/\-\.]*', t)))[:80]
        d['paths'] = sorted(set(re.findall(r'["\'](/api/[A-Za-z0-9_/\-\.?=&]*)', t)))[:80]
        m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', t, re.S)
        if m: d['next'] = m.group(1)[:4000]
        d['kw'] = [t[max(0, i.start()-200):i.start()+300] for i in re.finditer('예탁금|신용', t)][:6]
        out[name] = d
    except Exception as e: out[name] = repr(e)[:300]
    save()
g('naver_deposit', 'https://finance.naver.com/sise/sise_deposit.naver?page=1')
g('naver_deposit_euc', 'https://finance.naver.com/sise/sise_deposit.nhn')
g('mstock_deposit', 'https://m.stock.naver.com/marketindex/deposit', n=800)
for u in ('https://m.stock.naver.com/front-api/marketIndex/deposit?page=1&pageSize=20',
          'https://m.stock.naver.com/api/stocks/deposit?page=1&pageSize=20',
          'https://api.stock.naver.com/marketindex/deposit?page=1&pageSize=20',
          'https://m.stock.naver.com/front-api/sise/deposit?page=1&pageSize=20'):
    g('try:' + u, u, n=800)
g('freesis', 'https://freesis.kofia.or.kr/', n=300)
g('datagokr', 'https://apis.data.go.kr/', n=300)
