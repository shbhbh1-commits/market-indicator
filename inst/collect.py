"""5% 대량보유 보고(DART D001)로 운용사(국내·해외)의 지분 증감을 모은다.
사용: DART_API_KEY=... python3 inst/collect.py 시작YYYY-MM-DD 끝YYYY-MM-DD [out.json]
- 목록: OpenDART list.json(pblntf_detail_ty=D001), 3개월 이하 구간씩
- 변동: majorstock.json(회사별) → 보고별 보유주식·비율·증감·사유
- 업종: company.json induty_code(KSIC) → 섹터, 캐시 inst/corp_cache.json
- 가격: Yahoo 종가(추정 금액 = 증감 주식수 × 최근 종가)
키는 환경변수로만 받고 어디에도 쓰지 않는다."""
import json, os, sys, time, re, datetime as dt, urllib.request, urllib.parse
KEY = os.environ.get('DART_API_KEY', '').strip()
if not KEY and os.environ.get('DART_KEY_FILE'):
    KEY = open(os.path.expanduser(os.environ['DART_KEY_FILE'])).read().strip()
if not KEY: sys.exit('DART_API_KEY 없음')
HERE = os.path.dirname(os.path.abspath(__file__))
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36'}

def api(name, **p):
    u = f'https://opendart.fss.or.kr/api/{name}.json?' + urllib.parse.urlencode(dict(crtfc_key=KEY, **p))
    for i in range(4):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60))
        except Exception as e:
            time.sleep(2 + 3 * i)
    return {}

# ---- 보고자 분류 ----
def ftype(n):
    s = n.replace(' ', '')
    if '국민연금' in s: return '국민연금'
    if re.search(r'공무원연금|사학연금|공제회|연금공단|공단', s): return '연기금·공제회'
    if re.search(r'자산운용|투자자문|투자운용|자산관리|투자신탁|운용', s): return '국내 운용사'
    if re.search(r'생명과학|바이오|홀딩스$', s): return None
    if re.search(r'증권|보험|생명|화재|은행|금융지주|캐피탈|저축은행', s) and not re.search(r'[A-Za-z]{4,}', s): return '증권·보험·은행'
    if re.search(r'파트너스|인베스트먼트|프라이빗|에쿼티|벤처|창업투자|투자조합|사모|PE|신기술', s) and not re.search(r'[A-Za-z]{6,}', s): return '사모·VC'
    if re.search(r'[A-Za-z]', s) and len(re.findall(r'[A-Za-z]', s)) > len(s) * 0.5:
        if re.search(r'SECURITIESPLC|Securities\s*PLC|&CO\.?INT|&COINTL|InternationalPLC|SecuritiesAsia|BNPPARIBAS|SOCIETEGENERALE|CitigroupGlobalMarkets|MerrillLynch|GoldmanSachsInternational|UBSAG|MacquarieBank', s, re.I):
            return '외국 증권사(스왑·헤지)'
        if re.search(r'^FIL|Capital|Management|Investment|Invest|Asset|Advis|Fund|Partners|Bank|Securities|Trust|Global|Norges|BlackRock|Vanguard|Fidelity|JPMorgan|Morgan|Goldman|Templeton|Schroder|Wellington|Baillie|Aberdeen|Polar|Matthews|Dimensional|FMR|UBS|Nomura|Group|Holdings|LLP|LLC|L\.P|GIC|Temasek|Pension|Sovereign|Insurance', s, re.I):
            return '외국계'
        return None
    return None  # 사업회사·개인 등은 운용사 집계에서 뺀다

# ---- KSIC → 섹터 ----
KSIC = [('2611','반도체'),('2612','반도체'),('261','반도체'),('262','전자부품·기판'),('263','IT하드웨어·전자'),('264','통신장비'),('265','IT하드웨어·전자'),('266','IT하드웨어·전자'),
        ('2711','의료기기'),('271','의료기기'),('272','정밀·측정기기'),('27','정밀·측정기기'),('28','전기장비·전선·전력'),('2919','기계·설비'),('29','기계·설비'),
        ('3011','자동차'),('30','자동차·부품'),('311','조선·운송장비'),('31','조선·운송장비'),('21','제약·바이오'),('7210','제약·바이오'),('701','제약·바이오'),('20','화학'),('22','화학'),
        ('23','건자재'),('24','철강·비철·소재'),('25','금속가공'),('10','음식료'),('11','음식료'),('12','담배'),('13','섬유·의류'),('14','섬유·의류'),('15','섬유·의류'),('2042','화장품'),('204','화학'),
        ('17','종이·목재'),('16','종이·목재'),('18','인쇄·미디어'),('19','정유'),('35','유틸리티'),('36','유틸리티'),('41','건설'),('42','건설'),('45','유통'),('46','유통·상사'),('47','유통'),
        ('49','운송'),('50','운송'),('51','운송'),('52','운송'),('55','레저·호텔'),('56','레저·음식'),('58','소프트웨어·게임'),('59','미디어·엔터'),('60','미디어·엔터'),('61','통신'),('62','소프트웨어·IT서비스'),('63','소프트웨어·IT서비스'),
        ('641','은행·금융지주'),('6420','은행·금융지주'),('649','기타금융'),('65','보험'),('661','증권'),('66','기타금융'),('68','부동산'),('70','연구개발'),('71','전문서비스'),('72','전문서비스'),('73','전문서비스'),('74','사업서비스'),('75','사업서비스'),
        ('85','교육'),('86','의료'),('90','레저·문화'),('91','레저·문화')]
def sector(code, name=''):
    if re.search(r'스팩|기업인수목적', name or ''): return '스팩'
    c = str(code or '')
    for k, v in sorted(KSIC, key=lambda kv: -len(kv[0])):
        if c.startswith(k): return v
    return '기타'

def price(stock, cls):
    suf = {'Y': '.KS', 'K': '.KQ'}.get(cls)
    if not suf or not stock: return None
    u = f'https://query1.finance.yahoo.com/v8/finance/chart/{stock}{suf}?range=5d&interval=1d'
    try:
        r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=20))['chart']['result'][0]
        c = [x for x in r['indicators']['quote'][0]['close'] if x]
        return round(c[-1]) if c else None
    except Exception:
        return None

def num(s):
    try: return float(str(s).replace(',', ''))
    except Exception: return None

def main(a, b, out):
    t0 = time.time(); budget = float(os.environ.get('TIME_BUDGET', '0') or 0)
    a, b = dt.date.fromisoformat(a), dt.date.fromisoformat(b)
    lc_p = os.path.join(HERE, '_list_cache.json')
    lc = json.load(open(lc_p)) if os.path.exists(lc_p) else {}
    lkey = f'{a}_{b}'
    lst, s = (lc.get(lkey) or []), (b + dt.timedelta(days=1) if lc.get(lkey) else a)
    while s <= b:
        e = min(s + dt.timedelta(days=89), b); pg = 1
        while True:
            r = api('list', bgn_de=s.strftime('%Y%m%d'), end_de=e.strftime('%Y%m%d'), pblntf_detail_ty='D001', page_no=pg, page_count=100)
            if r.get('status') not in ('000', '013'): print('list 오류', r.get('status'), r.get('message'), file=sys.stderr)
            lst += r.get('list', [])
            if pg >= int(r.get('total_page') or 1): break
            pg += 1
        s = e + dt.timedelta(days=1)
    if lkey not in lc: json.dump({lkey: lst}, open(lc_p, 'w'), ensure_ascii=False)
    total = len(lst)
    keep = [x for x in lst if ftype(x['flr_nm'])]
    print(f'[감사] D001 총 {total}건 · 운용사 추정 {len(keep)}건', file=sys.stderr)
    cache_p = os.path.join(HERE, 'corp_cache.json')
    cache = json.load(open(cache_p)) if os.path.exists(cache_p) else {}
    rows, miss = [], 0
    corps = sorted({x['corp_code'] for x in keep})
    want = {x['rcept_no']: x for x in keep}
    ms_p = os.path.join(HERE, '_ms_cache.json')
    msc = json.load(open(ms_p)) if os.path.exists(ms_p) else {}
    today = str(dt.date.today()); partial = False
    for cc in corps:
        if budget and time.time() - t0 > budget:
            partial = True; break
        if msc.get(cc, {}).get('d') == today:
            ms = msc[cc]['list']
        else:
            ms = api('majorstock', corp_code=cc).get('list', [])
            msc[cc] = {'d': today, 'list': ms}
        if cc not in cache:
            c = api('company', corp_code=cc)
            cache[cc] = {'induty': c.get('induty_code'), 'cls': c.get('corp_cls'), 'stock': c.get('stock_code'), 'name': c.get('stock_name') or c.get('corp_name')}
        meta = cache[cc]
        if 'px' not in meta or meta.get('px_d') != str(b):
            meta['px'] = price(meta.get('stock'), meta.get('cls')); meta['px_d'] = str(b)
        found = {m['rcept_no']: m for m in ms}
        for rno, f in want.items():
            if f['corp_code'] != cc: continue
            m = found.get(rno)
            if not m: miss += 1; continue
            rt, d = num(m['stkrt']), num(m['stkrt_irds'])
            q, dq = num(m['stkqy']), num(m['stkqy_irds'])
            before = None if rt is None or d is None else round(rt - d, 2)
            resn = re.sub(r'\s+', ' ', m.get('report_resn') or '').strip()
            if before is not None and before < 5 <= (rt or 0): act = '신규 5%'
            elif rt is not None and rt < 5 and before and before >= 5: act = '5% 미만 이탈'
            elif d is not None and d > 0: act = '증가'
            elif d is not None and d < 0: act = '감소'
            else: act = '변동 없음·정정'
            if '대표보고자' in resn or '특별관계자 변동' in resn and abs(d or 0) < 0.3: act = '보고자 변경·기타'
            if f['report_nm'].startswith('[기재정정]'): act = '정정'
            px = meta.get('px')
            rows.append({'rcept_no': rno, 'date': f['rcept_dt'][:4] + '-' + f['rcept_dt'][4:6] + '-' + f['rcept_dt'][6:],
                         'corp': f['corp_name'], 'code': meta.get('stock') or f.get('stock_code'), 'mkt': {'Y': '코스피', 'K': '코스닥', 'N': '코넥스'}.get(meta.get('cls'), '기타'),
                         'sector': sector(meta.get('induty')), 'filer': m['repror'], 'ftype': ftype(m['repror']), 'report': '약식' if '약식' in f['report_nm'] else '일반',
                         'pct_before': before, 'pct_after': rt, 'pct_chg': d, 'shares': q, 'shares_chg': dq, 'action': act, 'reason_filed': resn[:160],
                         'price': px, 'value_chg_eok': round(dq * px / 1e8, 1) if (px and dq is not None) else None,
                         'url': 'https://dart.fss.or.kr/dsaf001/main.do?rcpNo=' + rno})
        time.sleep(0.15)
    json.dump(cache, open(cache_p, 'w'), ensure_ascii=False, indent=0)
    json.dump(msc, open(ms_p, 'w'), ensure_ascii=False)
    if partial:
        print(f'PARTIAL {sum(1 for c in corps if msc.get(c, {}).get("d") == today)}/{len(corps)}', file=sys.stderr); return
    rows.sort(key=lambda r: (r['date'], r['rcept_no']))
    meta = {'from': str(a), 'to': str(b), 'd001_total': total, 'kept': len(keep), 'rows': len(rows), 'unmatched': miss,
            'generated': dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')}
    json.dump({'meta': meta, 'rows': rows}, open(out, 'w'), ensure_ascii=False, indent=0)
    print('[감사]', json.dumps(meta, ensure_ascii=False), file=sys.stderr)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else os.path.join(HERE, 'raw.json'))
