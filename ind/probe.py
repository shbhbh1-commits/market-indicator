# 접속 점검 2: 공개 파일 내려받기·오피넷 기간 조회
import requests, json, time, re
out = {'run': time.strftime('%Y-%m-%d %H:%M:%S')}
S = requests.Session(); S.headers['User-Agent'] = 'Mozilla/5.0'
def rec(k, f):
    try: out[k] = f()
    except Exception as e: out[k] = 'ERR ' + repr(e)[:300]
    json.dump(out, open('ind/probe_out.json', 'w'), ensure_ascii=False, indent=1)
def dl(pk):
    r = S.get('https://www.data.go.kr/tcs/dss/selectFileDataDownload.do', params={'publicDataPk': '3076421', 'publicDataDetailPk': pk, 'fileDetailSn': '1'}, timeout=60)
    j = r.json(); o = {'keys': str(j)[:700]}
    a = j.get('atchFileId') or (j.get('fileDataRegistVO') or {}).get('atchFileId'); n = j.get('fileDetailSn') or 1
    b = S.get('https://www.data.go.kr/cmm/cmm/fileDownload.do', params={'atchFileId': a, 'fileDetailSn': n}, timeout=60)
    o['st'] = b.status_code; o['head'] = str(dict(b.headers))[:300]
    for e in ('utf-8-sig', 'cp949'):
        try: o['txt'] = b.content.decode(e)[:2500]; break
        except Exception: pass
    return o
for n, pk in [('2610', 'uddi:dfc1d9ad-98cb-4b30-bee2-fb5a325c998b'), ('2510', 'uddi:d8ebe2f4-533e-4be1-a967-c21427f10bd7'), ('2601', 'uddi:10f136f6-0e1f-4180-a903-9c6a6d073357')]:
    rec(n, lambda: dl(pk))
P = dict(TERM='D', HOLIDAY_YN='N', STA_Y='2026', STA_M='09', STA_D='01', END_Y='2026', END_M='12', END_D='08', STA_W='1', END_W='1')
def op(u, p):
    r = S.post('https://www.opinet.co.kr/' + u, data=p, timeout=60); t = r.text
    return {'st': r.status_code, 'names': sorted(set(re.findall(r'name="(\w+)"', t))), 'checked': re.findall(r'<input[^>]*checkbox[^>]*>', t)[:20], 'head': re.findall(r'<th[^>]*>.*?</th>', t, re.S)[:10],
            'rows': [re.sub(r'<[^>]+>|\s+', ' ', x)[:150] for tb in re.findall(r'<tbody id="tbody.*?</tbody>', t, re.S) for x in (re.findall(r'<tr>.*?</tr>', tb, re.S)[:3] + re.findall(r'<tr>.*?</tr>', tb, re.S)[-2:])]}
rec('prod', lambda: op('glopopdSelect.do', P))
for u in ('glopcoilSelect.do',): rec(u, lambda: op(u, P))
