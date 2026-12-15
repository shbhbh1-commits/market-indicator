import requests, json, os, urllib.parse
UA={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36'}
out={}
def t(name,u,**kw):
    try:
        r=requests.get(u,headers=UA,timeout=30,**kw); out[name]={'code':r.status_code,'body':r.text[:700]}
    except Exception as e: out[name]={'err':str(e)[:200]}
for c in ['KR2YT=RR','KR3YT=RR','KR10YT=RR']:
    t('nv_m_'+c,f'https://m.stock.naver.com/front-api/marketIndex/prices?category=bond&reutersCode={c}&page=1&pageSize=5')
    t('nv_api_'+c,f'https://api.stock.naver.com/marketindex/bond/{c}/prices?page=1&pageSize=5')
t('nv_fin_bond','https://finance.naver.com/marketindex/interestDailyQuote.naver?marketindexCd=IRR_GOVT03Y&page=1')
key=urllib.parse.unquote(os.environ.get('DATA_GO_KR_KEY','').strip())
for op in ['getBondYieldInfo','getBondMarketYield']:
    t('kofia_'+op,'https://apis.data.go.kr/1160100/service/GetBondTradInfoService/'+op if 'Trad' in op else 'https://apis.data.go.kr/1160100/service/GetKofiaStatisticsInfoService/'+op,params={'serviceKey':key,'resultType':'json','numOfRows':3})
t('ecos_nokey','https://ecos.bok.or.kr/api/StatisticSearch/sample/json/kr/1/5/817Y002/D/20261201/20261214/010200000')
json.dump(out,open('ind/probe_out.json','w'),ensure_ascii=False,indent=1)
