import requests,json,re,time
H={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36'}
out={}
def t(name,url,n=1500,enc=None):
    try:
        r=requests.get(url,headers=H,timeout=30)
        if enc: r.encoding=enc
        out[name]={'status':r.status_code,'len':len(r.text),'head':r.text[:n]}
    except Exception as e: out[name]={'err':str(e)}
t('wiki_sp500','https://en.wikipedia.org/wiki/List_of_S%26P_500_companies',800)
t('wiki_ndx','https://en.wikipedia.org/wiki/Nasdaq-100',300)
t('nikkei_comp','https://indexes.nikkei.co.jp/en/nkave/index/component?idx=nk225',300)
r=requests.get('https://indexes.nikkei.co.jp/en/nkave/index/component?idx=nk225',headers=H,timeout=30).text
i=r.find('7203'); out['nikkei_7203']=r[max(0,i-1500):i+500]
t('wiki_n225','https://en.wikipedia.org/wiki/Nikkei_225',300)
t('nv_mv','https://m.stock.naver.com/api/stocks/marketValue/KOSPI?page=1&pageSize=5',1500)
t('nv_upjong','https://finance.naver.com/sise/sise_group.naver?type=upjong',1500,'euc-kr')
t('nv_upjong_d','https://finance.naver.com/sise/sise_group_detail.naver?type=upjong&no=278',300,'euc-kr')
r=requests.get('https://finance.naver.com/sise/sise_group_detail.naver?type=upjong&no=278',headers=H,timeout=30);r.encoding='euc-kr'
out['nv_upjong_d_codes']=re.findall(r'code=(\d{6})',r.text)[:20]
t('nv_fchart','https://api.finance.naver.com/siseJson.naver?symbol=005930&requestType=1&startTime=20231201&endTime=20261206&timeframe=day',600)
t('nv_m_industry','https://m.stock.naver.com/api/stocks/industry?page=1&pageSize=5',800)
t('yh_jp','https://query1.finance.yahoo.com/v8/finance/chart/7203.T?range=3y&interval=1d',300)
t('yh_us','https://query2.finance.yahoo.com/v8/finance/chart/AAPL?range=3y&interval=1d',300)
json.dump(out,open('hl/probe_out.json','w'),ensure_ascii=False,indent=1)
