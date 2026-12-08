# 접속 점검: 폐골판지(공공데이터포털 3076421)·국제 석유제품가(오피넷). 키 내용은 기록하지 않는다.
import requests, json, time, os, re
out = {'run': time.strftime('%Y-%m-%d %H:%M:%S')}
K = os.environ.get('DATA_GO_KR_KEY', '').strip()
H = {'User-Agent': 'Mozilla/5.0'}
def clean(s): return s.replace(K, '***').replace(requests.utils.quote(K, safe=''), '***') if K else s
def rec(k, f):
    for a in range(2):
        try: out[k] = f(); break
        except Exception as e: out[k] = 'ERR ' + clean(repr(e))[:300]; time.sleep(3)
    json.dump(out, open('ind/probe_out.json', 'w'), ensure_ascii=False, indent=1)
def swagger():
    r = requests.get('https://infuser.odcloud.kr/oas/docs', params={'namespace': '3076421/v1'}, headers=H, timeout=60)
    j = r.json()
    return {p: (v.get('get') or {}).get('summary') for p, v in j['paths'].items()}
rec('swagger', swagger)
def odc(p):
    r = requests.get('https://api.odcloud.kr/api' + p, params={'page': 1, 'perPage': 100, 'returnType': 'JSON', 'serviceKey': requests.utils.unquote(K)}, headers=H, timeout=60)
    return [r.status_code, clean(r.text)[:6000]]
if isinstance(out['swagger'], dict):
    for p in list(out['swagger'])[-2:]: rec('odc:' + p, lambda p=p: odc(p))
def page():
    t = requests.get('https://www.data.go.kr/data/3076421/fileData.do', headers=H, timeout=60).text
    return [len(t), re.findall(r'.{0,120}(?:uddi|atchFileId|fileDetailSn|fn_fileDataDown|contentUrl).{0,160}', t)[:20]]
rec('page', page)
def op():
    r = requests.get('https://www.opinet.co.kr/glopopdSelect.do', headers=H, timeout=60); r.encoding = r.apparent_encoding
    t = r.text
    return {'st': r.status_code, 'len': len(t), 'forms': re.findall(r'<form[^>]*>', t), 'inputs': re.findall(r'<(?:input|select|option)[^>]*>[^<]*', t)[:150], 'js': re.findall(r'.{0,100}(?:\.do|submit\().{0,100}', t)[-40:], 'tables': re.sub(r'\s+', ' ', ' '.join(re.findall(r'<table.*?</table>', t, re.S)))[:6000]}
rec('opinet', op)
