# 접속 점검 3: 오피넷 원유 표 형식
import requests, json, re
P = dict(TERM='D', HOLIDAY_YN='N', STA_Y='2026', STA_M='12', STA_D='01', END_Y='2026', END_M='12', END_D='08', STA_W='1', END_W='1')
out = {}
for u in ('glopcoilSelect.do', 'glopopdSelect.do'):
    t = requests.post('https://www.opinet.co.kr/' + u, data=P, headers={'User-Agent': 'Mozilla/5.0'}, timeout=60).text
    out[u] = [re.sub(r'\s+', ' ', x)[:3500] for x in re.findall(r'<table.*?</table>', t, re.S)]
json.dump(out, open('ind/probe_out.json', 'w'), ensure_ascii=False, indent=1)
