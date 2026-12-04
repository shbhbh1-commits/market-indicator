import requests,re,json,os
H={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36'}
os.makedirs('probe/out',exist_ok=True)
out={}
def g(u,**k):
    try:
        r=requests.get(u,headers={**H,**k.get('h',{})},timeout=30); return r.status_code,r
    except Exception as e: return 'ERR',repr(e)[:200]
# A naver frgn
for p in (1,2):
    s,r=g(f'https://finance.naver.com/item/frgn.naver?code=170920&page={p}')
    if s==200: open(f'probe/out/frgn{p}.html','w').write(r.content.decode('euc-kr','ignore'))
    out[f'frgn{p}']=s
# B mobile apis
for u in ['https://m.stock.naver.com/api/stock/170920/trend?pageSize=30','https://m.stock.naver.com/api/stock/170920/integration',
          'https://finance.daum.net/api/investor/A170920/days?page=1&perPage=30&fieldName=changeRate&order=desc&details=true&pagination=true']:
    s,r=g(u,h={'Referer':'https://finance.daum.net/quotes/A170920'})
    out[u]=[s, r.text[:3000] if s!='ERR' else r]
# C tradedata
for u in ['https://tradedata.go.kr/cts/index.do','https://tradedata.go.kr/cts/hmpg/openITGG0302Q.do','https://www.data.go.kr/data/15134343/openapi.do','https://apis.data.go.kr/1220000/sggnPerPrlstImexp/getSggnPerPrlstImexpList']:
    s,r=g(u)
    if s!='ERR':
        t=r.text; out[u]=[s,len(t),sorted(set(re.findall(r'["\'](/[\w/]+\.do)',t)))[:200],sorted(set(re.findall(r'https?://apis\.data\.go\.kr/[\w/]+',t)))]
        open('probe/out/'+re.sub(r'\W','_',u)[-60:]+'.html','w').write(t)
    else: out[u]=[s,r]
json.dump(out,open('probe/out/p2.json','w'),ensure_ascii=False,indent=1)
