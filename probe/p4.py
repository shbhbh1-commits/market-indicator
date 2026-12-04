import requests,re,io,json
import pandas as pd
H={'User-Agent':'Mozilla/5.0'}
t=requests.get('https://www.jnto.go.jp/statistics/data/visitors-statistics/',headers=H,timeout=30).text
links=sorted(set(re.findall(r'/statistics/data/_files/\d+_\d+-\d+\.(?:xlsx|xls|pdf)',t)))
out={'links':links}
x=[l for l in links if l.endswith('-5.xlsx')]
if x:
    b=requests.get('https://www.jnto.go.jp'+x[0],headers=H,timeout=60).content
    xl=pd.ExcelFile(io.BytesIO(b)); out['sheets']=xl.sheet_names
    for sh in xl.sheet_names[-2:]+xl.sheet_names[:1]:
        df=xl.parse(sh,header=None); out[sh]=df.iloc[:14,:16].astype(str).values.tolist()
json.dump(out,open('probe/jnto.json','w'),ensure_ascii=False,indent=0)
