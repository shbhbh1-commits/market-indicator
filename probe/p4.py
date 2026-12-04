import requests,json,re
H={'User-Agent':'Mozilla/5.0'}
t=requests.get('https://www.data.go.kr/data/15094809/openapi.do',headers=H,timeout=30).text
i=t.find('const swaggerJson = `'); j=t.find('`;',i)
sw=t[i+21:j]
open('probe/sw_15094809.json','w').write(sw)
# naver deposit page
r=requests.get('https://finance.naver.com/sise/sise_deposit.naver',headers=H,timeout=30)
open('probe/naver_deposit.html','w').write(r.content.decode('utf-8','ignore'))
