# 한·미·일 52주 신고가·신저가 + 섹터 집계 + 수출 선행성 + 커플링 + 전일 강·약세
# 출력: dash/hl_events.json, hl_sectors.json, hl_weekly.json, hl_lead.json, hl_couple.json, hl_movers.json, hl/raw_meta.json
# 소스: 미국 S&P500·나스닥100(위키 구성종목, 야후 일봉) / 일본 닛케이225(닛케이 구성종목, 야후) / 한국 네이버 업종·일봉(시총 KR_MIN 이상)
import requests, json, re, time, io, os, sys, math, datetime as dt
from concurrent.futures import ThreadPoolExecutor
import pandas as pd, numpy as np

H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36'}
KR_MIN = 3000  # 억원: 시총 3천억 이상
LOG = []
def log(*a):
    s = ' '.join(str(x) for x in a); LOG.append(s); print(s, flush=True)
def get(url, enc=None, tries=3):
    for i in range(tries):
        try:
            r = requests.get(url, headers=H, timeout=30)
            if r.status_code == 200:
                if enc: r.encoding = enc
                return r
            if r.status_code == 429: time.sleep(5 + 5 * i)
        except Exception as e:
            time.sleep(2)
    return None

# ── 공통 섹터(버킷) ───────────────────────────────────────────
B = ['반도체', '반도체장비·부품', 'IT하드웨어·전자', '소프트웨어·인터넷', '통신', '자동차·부품', '2차전지', '조선',
     '기계·설비', '전력기기·전선', '방산·항공우주', '건설·건자재', '화학', '정유·에너지', '철강·비철·소재',
     '제약·바이오·헬스', '금융', '화장품·음식료', '유통·소비재', '미디어·엔터·게임', '운송·물류', '유틸리티', '부동산', '상사·지주·기타']
def kw(name, rules):
    n = name.lower()
    for b, ks in rules:
        if any(k.lower() in n for k in ks): return b
    return '상사·지주·기타'
US_RULES = [
    ('반도체장비·부품', ['semiconductor materials']), ('반도체', ['semiconductors']),
    ('IT하드웨어·전자', ['technology hardware', 'electronic', 'communications equipment']),
    ('소프트웨어·인터넷', ['software', 'internet', 'it consulting', 'interactive media', 'data processing', 'technology distributors']),
    ('미디어·엔터·게임', ['movies', 'broadcasting', 'cable', 'publishing', 'advertising', 'interactive home', 'entertainment']),
    ('통신', ['telecom']), ('자동차·부품', ['automobile', 'automotive parts', 'tires', 'motorcycle']),
    ('전력기기·전선', ['electrical components', 'heavy electrical']), ('방산·항공우주', ['aerospace']),
    ('화학', ['chemical', 'fertilizer', 'industrial gases']),
    ('기계·설비', ['machinery', 'industrial conglomerates', 'trading companies', 'electrical', 'diversified support']), ('건설·건자재', ['building', 'construction', 'homebuilding']), ('정유·에너지', ['oil', 'gas refining', 'coal']),
    ('철강·비철·소재', ['steel', 'copper', 'gold', 'aluminum', 'metals', 'mining', 'paper', 'packaging', 'containers']),
    ('제약·바이오·헬스', ['pharma', 'biotech', 'health', 'life sciences', 'managed']),
    ('금융', ['bank', 'insurance', 'capital markets', 'asset management', 'exchanges', 'consumer finance', 'investment banking', 'transaction', 'financial', 'reinsurance', 'insurance brokers', 'mortgage', 'multi-sector holdings']),
    ('화장품·음식료', ['personal care', 'food', 'soft drinks', 'brewers', 'distillers', 'tobacco', 'agricultural products']),
    ('운송·물류', ['air freight', 'airlines', 'rail', 'trucking', 'marine', 'cargo', 'logistics', 'passenger']),
    ('유틸리티', ['utilities', 'power producers', 'water']), ('부동산', ['reit', 'real estate']),
    ('유통·소비재', ['retail', 'apparel', 'restaurant', 'hotel', 'casino', 'leisure', 'household', 'home furnish', 'consumer', 'footwear', 'housewares', 'distributors', 'merchandise', 'education', 'services']),
]
JP_RULES = [
    ('화장품·음식료', ['foods', 'fishery']), ('유통·소비재', ['textile', 'retail', 'services', 'other manufacturing']),
    ('철강·비철·소재', ['pulp', 'glass', 'steel', 'nonferrous', 'mining', 'rubber']), ('화학', ['chemical']),
    ('제약·바이오·헬스', ['pharma']), ('정유·에너지', ['petroleum']), ('상사·지주·기타', ['trading']),
    ('건설·건자재', ['construction']), ('IT하드웨어·전자', ['electric machinery', 'precision']), ('기계·설비', ['machinery']),
    ('조선', ['shipbuilding']), ('자동차·부품', ['automobile', 'other transportation']),
    ('금융', ['bank', 'financ', 'securities', 'insurance']), ('부동산', ['real estate']),
    ('운송·물류', ['railway', 'land transport', 'marine transport', 'air transport', 'warehous']),
    ('통신', ['communication']), ('유틸리티', ['electric power', 'gas']),
]
JP_FIX = {'8035': '반도체장비·부품', '6857': '반도체장비·부품', '6146': '반도체장비·부품', '7735': '반도체장비·부품', '6920': '반도체장비·부품',
          '6525': '반도체장비·부품', '7729': '반도체장비·부품', '4063': '반도체장비·부품', '3436': '반도체장비·부품', '6723': '반도체', '6526': '반도체', '285A': '반도체',
          '7011': '방산·항공우주', '7012': '방산·항공우주', '7013': '방산·항공우주', '5801': '전력기기·전선', '5802': '전력기기·전선', '5803': '전력기기·전선',
          '6501': '전력기기·전선', '6503': '전력기기·전선', '9984': '소프트웨어·인터넷', '4755': '소프트웨어·인터넷', '4689': '소프트웨어·인터넷', '6098': '소프트웨어·인터넷',
          '4704': '소프트웨어·인터넷', '9613': '소프트웨어·인터넷', '4307': '소프트웨어·인터넷', '7974': '미디어·엔터·게임', '9766': '미디어·엔터·게임', '9697': '미디어·엔터·게임',
          '7832': '미디어·엔터·게임', '6758': '미디어·엔터·게임', '4911': '화장품·음식료', '4452': '화장품·음식료', '6752': 'IT하드웨어·전자', '3697': '소프트웨어·인터넷', '9602': '미디어·엔터·게임', '6532': '소프트웨어·인터넷', '6702': '소프트웨어·인터넷', '6701': 'IT하드웨어·전자', '9984': '소프트웨어·인터넷'}
KR_RULES = [
    ('반도체장비·부품', ['반도체', '디스플레이장비']), ('IT하드웨어·전자', ['전자장비', '전자제품', '핸드셋', '컴퓨터', '사무용전자', '디스플레이패널', '통신장비', '가정용기기']),
    ('소프트웨어·인터넷', ['소프트웨어', 'it서비스', '양방향미디어', '인터넷']), ('미디어·엔터·게임', ['게임', '방송', '광고', '출판', '엔터']),
    ('통신', ['통신서비스']), ('2차전지', ['전기제품']), ('자동차·부품', ['자동차']), ('조선', ['조선']),
    ('전력기기·전선', ['전기장비', '전기유틸']), ('방산·항공우주', ['우주항공', '국방']), ('기계·설비', ['기계', '복합기업', '상업서비스']),
    ('건설·건자재', ['건설', '건축']), ('화학', ['화학', '포장재']), ('정유·에너지', ['석유', '에너지']),
    ('철강·비철·소재', ['철강', '비철', '종이']), ('제약·바이오·헬스', ['제약', '생물', '건강', '생명과학']),
    ('금융', ['은행', '증권', '보험', '카드', '금융', '창업투자']), ('화장품·음식료', ['화장품', '식품', '음료', '담배']),
    ('운송·물류', ['해운', '항공', '운송', '물류']), ('유틸리티', ['유틸리티', '독립전력']), ('부동산', ['부동산']),
    ('유통·소비재', ['백화점', '호텔', '섬유', '의류', '판매', '소매', '가구', '교육', '레저', '소비자', '무역']),
]
KR_FIX = {'005930': '반도체', '000660': '반도체', '005935': '반도체'}

# ── 구성종목 ─────────────────────────────────────────────
def us_universe():
    out = {}
    r = get('https://en.wikipedia.org/wiki/List_of_S%26P_500_companies')
    t = pd.read_html(io.StringIO(r.text))[0]
    for _, x in t.iterrows():
        s = str(x['Symbol']).replace('.', '-')
        out[s] = {'code': s, 'name': x['Security'], 'sector': x['GICS Sub-Industry'], 'bucket': kw(x['GICS Sub-Industry'], US_RULES)}
    r = get('https://en.wikipedia.org/wiki/Nasdaq-100')
    for t in pd.read_html(io.StringIO(r.text)):
        cols = [str(c) for c in t.columns]
        if 'Ticker' in cols and any('Sub-Industry' in c for c in cols):
            sc = [c for c in cols if 'Sub-Industry' in c][0]; nc = 'Company' if 'Company' in cols else cols[0]
            for _, x in t.iterrows():
                s = str(x['Ticker']).replace('.', '-')
                if s not in out: out[s] = {'code': s, 'name': x[nc], 'sector': x[sc], 'bucket': kw(x[sc], US_RULES)}
    return out
def jp_universe():
    out = {}
    r = get('https://indexes.nikkei.co.jp/en/nkave/index/component?idx=nk225')
    for sec, body in re.findall(r'idx-section-subheading">([^<]+)</h3>(.*?)</table>', r.text, re.S):
        sec = sec.replace('&amp;', '&').strip()
        for code, name in re.findall(r'<td>\s*([0-9A-Z]{4})\s*</td>\s*<td>([^<]+)</td>', body):
            out[code] = {'code': code, 'name': name.replace('&amp;', '&').strip().title(), 'sector': sec, 'bucket': JP_FIX.get(code) or kw(sec, JP_RULES)}
    return out
def kr_universe():
    out = {}; groups = []
    for p in range(1, 4):
        r = get(f'https://m.stock.naver.com/api/stocks/industry?page={p}&pageSize=50')
        if not r: break
        g = r.json().get('groups', [])
        groups += g
        if len(g) < 50: break
    log('KR 업종', len(groups))
    def members(g):
        rows = []
        for p in range(1, 8):
            r = get(f'https://m.stock.naver.com/api/stocks/industry/{g["no"]}?page={p}&pageSize=100')
            if not r: break
            j = r.json(); st = j.get('stocks') or []
            rows += st
            if len(st) < 100: break
        return g, rows
    with ThreadPoolExecutor(6) as ex:
        for g, rows in ex.map(members, groups):
            for s in rows:
                try: mv = float(str(s.get('marketValue', '0')).replace(',', ''))  # 억원
                except Exception: mv = 0
                if s.get('stockEndType', 'stock') != 'stock' or mv < KR_MIN: continue
                c = s['itemCode']
                out[c] = {'code': c, 'name': s['stockName'], 'sector': g['name'], 'bucket': KR_FIX.get(c) or kw(g['name'], KR_RULES), 'mcap': round(mv),
                          'mkt': 'KOSDAQ' if str(s.get('sosok')) == '1' else 'KOSPI'}
    return out

# ── 일봉 ───────────────────────────────────────────────
START = (dt.date.today() - dt.timedelta(days=365 * 4 + 30))
def yahoo(sym):
    r = get(f'https://query2.finance.yahoo.com/v8/finance/chart/{sym}?range=5y&interval=1d')
    if not r: return None
    try:
        j = r.json()['chart']['result'][0]; q = j['indicators']['quote'][0]
        d = pd.DataFrame({'h': q['high'], 'l': q['low'], 'c': q['close']}, index=pd.to_datetime(j['timestamp'], unit='s') + pd.Timedelta(seconds=j['meta'].get('gmtoffset', 0)))
        d.index = d.index.normalize(); d = d.dropna(); d = d[~d.index.duplicated(keep='last')]
        return d[d.index >= pd.Timestamp(START)]
    except Exception: return None
def naver(code):
    r = get(f'https://api.finance.naver.com/siseJson.naver?symbol={code}&requestType=1&startTime={START:%Y%m%d}&endTime={dt.date.today():%Y%m%d}&timeframe=day')
    if not r: return None
    try:
        rows = json.loads(r.text.strip().replace("'", '"'))[1:]
        d = pd.DataFrame([{'d': pd.Timestamp(x[0]), 'h': x[2], 'l': x[3], 'c': x[4]} for x in rows if x[4]]).set_index('d')
        # 거래정지일은 네이버가 고가·저가를 0으로 준다 → 종가로 채움(0 저가가 가짜 신저가·off_lo=Infinity를 만듦)
        d.loc[d['h'] <= 0, 'h'] = d['c']; d.loc[d['l'] <= 0, 'l'] = d['c']
        return d
    except Exception: return None
def fetch(uni, fn, sfx=''):
    keys = list(uni); px = {}
    def one(k):
        time.sleep(0.15); return k, fn(k + sfx)
    with ThreadPoolExecutor(8) as ex:
        for k, d in ex.map(one, keys):
            if d is not None and len(d) > 260: px[k] = d
    return px

# ── 계산 ───────────────────────────────────────────────
W = 250  # 52주 ≈ 250거래일
def events(d):
    ph = d['h'].rolling(W).max().shift(1); pl = d['l'].rolling(W).min().shift(1)
    return (d['h'] > ph), (d['l'] < pl)
def breadth(P, U):
    """버블 점수용 시장 폭: 50일선·200일선 위 종목 비율(일별, 최근 3년) + 한국 상위 2종목 시총 비중. → hl/raw_breadth.json"""
    out = {'generated': dt.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'), 'mkts': {}}
    for m in P:
        if not P[m]: continue
        C = pd.DataFrame({k: d['c'] for k, d in P[m].items()}).sort_index()
        C = C[~C.index.duplicated(keep='last')].ffill(limit=3)
        a50 = (C > C.rolling(50, min_periods=45).mean()).where(C.notna()); a200 = (C > C.rolling(200, min_periods=180).mean()).where(C.notna())
        n50 = C.rolling(50, min_periods=45).mean().notna().sum(axis=1)
        s50 = (a50.sum(axis=1) / n50.replace(0, np.nan) * 100); s200 = (a200.sum(axis=1) / C.rolling(200, min_periods=180).mean().notna().sum(axis=1).replace(0, np.nan) * 100)
        df = pd.DataFrame({'a50': s50, 'a200': s200, 'n': n50}).dropna().iloc[-760:]
        out['mkts'][m] = [{'d': i.strftime('%Y-%m-%d'), 'a50': round(float(r.a50), 1), 'a200': round(float(r.a200), 1), 'n': int(r.n)} for i, r in df.iterrows()]
    try:
        caps = sorted(((u.get('mcap') or 0), k) for k, u in U['KR'].items())
        tot = sum(c for c, _ in caps); top = caps[-2:]
        out['kr_top2'] = {'share': round(sum(c for c, _ in top) / tot * 100, 1) if tot else None, 'names': [U['KR'][k]['name'] for _, k in top],
                          'base': f'시총 {KR_MIN}억 이상 {len(caps)}종목 합계 대비'}
    except Exception as e: log('[주의] 상위 2종목 비중 실패', str(e)[:100])
    json.dump(out, open('hl/raw_breadth.json', 'w'), ensure_ascii=False)
    log('시장 폭', {m: v[-1] for m, v in out['mkts'].items() if v})

def main():
    U = {'US': us_universe(), 'JP': jp_universe(), 'KR': kr_universe()}
    for m in U: log(m, '구성종목', len(U[m]))
    P = {'US': fetch(U['US'], yahoo), 'JP': fetch(U['JP'], yahoo, '.T'), 'KR': fetch(U['KR'], naver)}
    for m in P: log(m, '일봉', len(P[m]))
    try: breadth(P, U)
    except Exception as e: log('[주의] 시장 폭(버블 점수용) 계산 실패', str(e)[:150])
    ev_rows, weekly, sect, movers = [], [], [], []
    bidx = {}  # (mkt,bucket) -> 일별 동일가중 지수
    for m in P:
        if not P[m]: continue
        days = sorted(set().union(*[d.index for d in P[m].values()]))
        last = days[-1]; wk_days = days[-5:]; wk0 = wk_days[0]
        hi_cnt = pd.Series(0, index=days); lo_cnt = pd.Series(0, index=days)
        rets = {}
        for k, d in P[m].items():
            u = U[m][k]; nh, nl = events(d)
            hi_cnt = hi_cnt.add(nh.astype(int).reindex(days, fill_value=0), fill_value=0)
            lo_cnt = lo_cnt.add(nl.astype(int).reindex(days, fill_value=0), fill_value=0)
            rets[k] = d['c'].pct_change()
            c = d['c']; i0 = c.index.searchsorted(wk0)
            if d.index[-1] < wk0: continue
            prev = c.iloc[i0 - 1] if i0 > 0 else c.iloc[0]
            hi52 = d['h'].iloc[-W:].max(); lo52 = d['l'].iloc[-W:].min()
            for typ, s in (('신고가', nh), ('신저가', nl)):
                hit = s[s.index >= wk0]; hit = hit[hit]
                if len(hit):
                    ev_rows.append({'mkt': m, 'code': k, 'name': u['name'], 'bucket': u['bucket'], 'sector': u['sector'], 'type': typ,
                                    'date': hit.index[-1].strftime('%Y-%m-%d'), 'days': int(len(hit)), 'close': round(float(c.iloc[-1]), 2),
                                    'chg_w': round((c.iloc[-1] / prev - 1) * 100, 1), 'off_hi': round((c.iloc[-1] / hi52 - 1) * 100, 1),
                                    'off_lo': round((c.iloc[-1] / lo52 - 1) * 100, 1), 'mcap': u.get('mcap'), 'reason': ''})
            if d.index[-1] == last and len(c) > 2:
                movers.append({'mkt': m, 'code': k, 'name': u['name'], 'bucket': u['bucket'], 'chg': round((c.iloc[-1] / c.iloc[-2] - 1) * 100, 2), 'date': last.strftime('%Y-%m-%d'), 'mcap': u.get('mcap')})
        # 주간 신고가·신저가 개수(최근 104주)
        wk = pd.DataFrame({'h': hi_cnt, 'l': lo_cnt}); wk.index = pd.to_datetime(wk.index)
        g = wk.resample('W-FRI').sum().iloc[-104:]
        n = len(P[m])
        for t, x in g.iterrows():
            weekly.append({'week': t.strftime('%Y-%m-%d'), 'mkt': m, 'highs': int(x['h']), 'lows': int(x['l']), 'net': int(x['h'] - x['l']), 'n': n})
        # 섹터 지수(동일가중, 일간 수익률 평균)
        R = pd.DataFrame(rets).reindex(days).clip(-0.5, 0.5)
        for b in B:
            ks = [k for k in R.columns if U[m][k]['bucket'] == b]
            if len(ks) < (2 if m != 'JP' else 1): continue
            idx = (1 + R[ks].mean(axis=1).fillna(0)).cumprod(); bidx[(m, b)] = idx
            e = [r for r in ev_rows if r['mkt'] == m and r['bucket'] == b]
            sect.append({'mkt': m, 'bucket': b, 'n': len(ks), 'highs': sum(r['type'] == '신고가' for r in e), 'lows': sum(r['type'] == '신저가' for r in e),
                         'ret1w': round((idx.iloc[-1] / idx.iloc[-6] - 1) * 100, 1), 'ret4w': round((idx.iloc[-1] / idx.iloc[-21] - 1) * 100, 1),
                         'ret13w': round((idx.iloc[-1] / idx.iloc[-64] - 1) * 100, 1), 'off_hi': round((idx.iloc[-1] / idx.iloc[-W:].max() - 1) * 100, 1)})
        log(m, '이번 주', wk0.date(), '~', last.date(), '신고가', sum(r['type'] == '신고가' and r['mkt'] == m for r in ev_rows), '신저가', sum(r['type'] == '신저가' and r['mkt'] == m for r in ev_rows))
    # 전일 강·약세(한국은 시총 1조 이상만)
    mv_rows = []
    for m in P:
        L = [x for x in movers if x['mkt'] == m and (m != 'KR' or (x['mcap'] or 0) >= 10000)]
        L.sort(key=lambda x: x['chg'])
        for x in L[::-1][:5]: mv_rows.append({**x, 'dir': '강세', 'reason': ''})
        for x in L[:5]: mv_rows.append({**x, 'dir': '약세', 'reason': ''})
    # 커플링: 주간 수익률 52주 상관, 13주 수익률
    cp = []
    def wret(s): s = s.copy(); s.index = pd.to_datetime(s.index); return s.resample('W-FRI').last().pct_change().iloc[-53:]
    for b in B:
        ser = {m: bidx[(m, b)] for m in ('KR', 'US', 'JP') if (m, b) in bidx}
        if 'KR' not in ser or len(ser) < 2: continue
        row = {'bucket': b}
        w = {m: wret(s) for m, s in ser.items()}
        for m, s in ser.items():
            row[f'{m.lower()}13'] = round((s.iloc[-1] / s.iloc[-64] - 1) * 100, 1); row[f'{m.lower()}4'] = round((s.iloc[-1] / s.iloc[-21] - 1) * 100, 1)
        for m in ('US', 'JP'):
            if m in w:
                a = pd.concat([w['KR'], w[m]], axis=1).dropna()
                a13 = a.iloc[-13:]
                row[f'corr_{m.lower()}'] = round(float(a.corr().iloc[0, 1]), 2) if len(a) > 20 else None
                row[f'corr13_{m.lower()}'] = round(float(a13.corr().iloc[0, 1]), 2) if len(a13) > 8 else None
                same = (row['kr4'] >= 0) == (row[f'{m.lower()}4'] >= 0)
                row[f'state_{m.lower()}'] = '커플링' if same and (row[f'corr13_{m.lower()}'] or 0) >= 0.3 else ('디커플링' if not same else '약한 동행')
        cp.append(row)
    # 수출 선행성
    lead = lead_lag(bidx)
    if not lead:  # 수출 시계열을 못 읽은 날은 직전 결과 유지(빈 화면 방지)
        try: lead = json.load(open('hl/raw_hl_lead.json')) or []
        except Exception: lead = []
        if not lead:
            try: lead = json.load(open('dash/hl_lead.json')) or []
            except Exception: lead = []
    meta = {'generated': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'universe': {m: len(P[m]) for m in P},
            'week': {m: [sorted(set().union(*[d.index for d in P[m].values()]))[-5].strftime('%Y-%m-%d'), sorted(set().union(*[d.index for d in P[m].values()]))[-1].strftime('%Y-%m-%d')] for m in P if P[m]},
            'kr_min_mcap_eok': KR_MIN, 'unmapped': {m: sorted({U[m][k]['sector'] for k in U[m] if U[m][k]['bucket'] == '상사·지주·기타' and not any(kk.lower() in str(U[m][k]['sector']).lower() for b_, ks_ in {'US': US_RULES, 'JP': JP_RULES, 'KR': KR_RULES}[m] if b_ == '상사·지주·기타' for kk in ks_)}) for m in U}, 'log': LOG[-40:]}
    ev_rows = [r for r in ev_rows if all(isinstance(r[k], (int, float)) and math.isfinite(r[k]) for k in ('close', 'chg_w', 'off_hi', 'off_lo'))]
    for name, obj in (('hl_events', ev_rows), ('hl_sectors', sect), ('hl_weekly', weekly), ('hl_couple', cp), ('hl_lead', lead), ('hl_movers', mv_rows)):
        json.dump(obj, open(f'hl/raw_{name}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    json.dump(meta, open('hl/raw_meta.json', 'w'), ensure_ascii=False, indent=1)

EXP = {  # 버킷 → 관세청 수출 시계열(ind_series id, label)
    '반도체': [('semi_hs_mem', '전체', '메모리 반도체 수출')], '반도체장비·부품': [('semi_hs_mem', '전체', '메모리 반도체 수출')],
    '자동차·부품': [('car_exp', '전체', '자동차 수출'), ('parts_exp', '전체', '자동차부품 수출')], '2차전지': [('battery_exp', '전체', '이차전지 수출')],
    '조선': [('ship_exp', '전체', '선박 수출')], '전력기기·전선': [('xfmr_exp', '전체', '변압기 수출'), ('cable_exp', '전체', '전선 수출')],
    '기계·설비': [('mt_exp', '전체', '공작기계 수출'), ('excav_exp', '전체', '굴삭기 수출')], '화장품·음식료': [('cosme_exp', '전체', '화장품 수출'), ('ramen_exp', '전체', '라면 수출')],
    '화학': [('exp_volume', '화학제품', '화학제품 수출물량')], '철강·비철·소재': [('pipe_us', '미국', '강관 대미 수출')],
}
def lead_lag(bidx):
    try: S = json.load(open('dash/ind_series.json'))
    except Exception: return []
    rows = []
    for b, lst in EXP.items():
        for sid, lab, title in lst:
            pts = sorted((r['date'][:7], r['value']) for r in S if r['id'] == sid and r['label'] == lab and r['value'] is not None)
            if len(pts) < 20: continue
            e = pd.Series({pd.Period(d, 'M'): v for d, v in pts}).sort_index()
            e3 = e.rolling(3).sum()  # 월별 변동이 커서 3개월 합
            ey = (e3 / e3.shift(12) - 1) * 100; ey = ey.dropna()
            for m in ('KR', 'US', 'JP'):
                if (m, b) not in bidx: continue
                s = bidx[(m, b)].copy(); s.index = pd.to_datetime(s.index)
                pm = s.resample('ME').last(); pm.index = pm.index.to_period('M')
                py = (pm / pm.shift(12) - 1) * 100; py = py.dropna()
                best = None; cors = {}
                for k in range(-6, 7):  # k>0: 주가가 k개월 먼저 움직임
                    a = pd.concat([py.shift(k), ey], axis=1).dropna()
                    if len(a) >= 12:
                        c = float(a.corr().iloc[0, 1]); cors[k] = round(c, 2)
                        if best is None or c > best[1]: best = (k, c, len(a))
                if not best: continue
                # 최근 방향
                ed = ey.iloc[-1] - ey.iloc[-4] if len(ey) > 4 else None
                pd_ = py.iloc[-1] - py.iloc[-4] if len(py) > 4 else None
                def peak(x):
                    x = x.iloc[-24:]; return str(x.idxmax()), str(x.idxmin())
                ep, et = peak(ey); pp, pt = peak(py)
                sec_now = (s.iloc[-1] / s.iloc[-W:].max() - 1) * 100
                if ed is not None and pd_ is not None:
                    if pd_ < 0 and ed > 0: state = '주가 먼저 꺾임 — 수출은 아직 개선'
                    elif pd_ > 0 and ed < 0: state = '주가 먼저 반등 — 수출은 아직 둔화'
                    elif pd_ > 0 and ed > 0: state = '동행 개선'
                    else: state = '동행 둔화'
                else: state = '판단 불가'
                rows.append({'bucket': b, 'mkt': m, 'export': title, 'export_id': sid, 'lag': best[0], 'corr': round(best[1], 2), 'n': best[2], 'cors': cors,
                             'exp_yoy': round(float(ey.iloc[-1]), 1), 'exp_month': str(ey.index[-1]), 'exp_chg3m': round(float(ed), 1) if ed is not None else None,
                             'px_yoy': round(float(py.iloc[-1]), 1), 'px_chg3m': round(float(pd_), 1) if pd_ is not None else None,
                             'exp_peak': ep, 'exp_trough': et, 'px_peak': pp, 'px_trough': pt, 'off_hi': round(float(sec_now), 1), 'state': state,
                             'ser': [{'m': str(k), 'px': round(float(py[k]), 1) if k in py.index else None, 'ex': round(float(ey[k]), 1) if k in ey.index else None} for k in sorted(set(py.index[-30:]) | set(ey.index[-30:]))]})
    return rows

if __name__ == '__main__':
    main()
