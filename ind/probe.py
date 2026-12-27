# 접속 점검 7: stock.naver.com 증시자금동향 표 본문·페이지 구조
import json, re, requests
out = {}
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36'}
def save(): json.dump(out, open('ind/probe_out.json', 'w'), ensure_ascii=False, indent=1)
for u in ('https://stock.naver.com/market/stock/kr/deposit', 'https://stock.naver.com/market/stock/kr/deposit?page=2', 'https://finance.naver.com/sise/sise_deposit.naver?page=3'):
    try:
        r = requests.get(u, headers=UA, timeout=(15, 40)); t = r.text
        i = t.find('<tbody')
        out[u] = {'final': r.url, 'status': r.status_code, 'tbody': t[i:i+3000],
                  'rows': [re.sub(r'<[^>]+>', '|', x)[:300] for x in re.findall(r'<tr[^>]*>(.*?)</tr>', t, re.S)][:6],
                  'ntr': len(re.findall(r'<tr', t)), 'pag': [t[m.start()-200:m.start()+400] for m in re.finditer('pagination|page=', t)][:3],
                  'scripts': sorted(set(re.findall(r'src="([^"]+\.js)"', t)))[:40],
                  'fetchapi': sorted(set(re.findall(r'https?://[a-z.\-]*(?:stock|finance)[a-z.\-]*\.naver\.com/[A-Za-z0-9_/\-]+', t)))[:40]}
    except Exception as e: out[u] = repr(e)[:300]
    save()
