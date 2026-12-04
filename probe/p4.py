import requests,json,re
H={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36'}
out={}
for u in ['https://finance.naver.com/sise/sise_deposit.naver','https://freesis.kofia.or.kr/','https://freesis.kofia.or.kr/stat/FreeSIS.do?parentDivId=MSIS10000000000000&serviceId=STATSCU0100000060']:
    try:
        r=requests.get(u,headers=H,timeout=25); t=r.content.decode('euc-kr','ignore') if 'naver' in u else r.text
        out[u]=[r.status_code,len(t)]
        if 'naver' in u:
            rows=[]
            for tr in re.findall(r'<tr[^>]*>(.*?)</tr>',t,re.S):
                tds=[re.sub(r'<[^>]+>|\s+',' ',x).strip() for x in re.findall(r'<td[^>]*>(.*?)</td>',tr,re.S)]
                if tds and re.match(r'\d\d\.\d\d\.\d\d',tds[0]): rows.append(tds)
            out['naver_rows']=rows[:8]; out['naver_head']=re.findall(r'<th[^>]*>(.*?)</th>',t,re.S)[:20]
    except Exception as e: out[u]=repr(e)[:200]
json.dump(out,open('probe/p4.json','w'),ensure_ascii=False,indent=1)
