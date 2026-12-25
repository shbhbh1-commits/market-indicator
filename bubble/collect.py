# 버블 점수(민스키·킨들버거 틀, tradermonty us-market-bubble-detector v2.1을 한·미·일로 확장)
# 정량 6개 지표 × 0~2점 = 12점 + 정성 가점(최대 +3, bubble/qual.json에 근거와 함께 수동 기록) → 0~15점
# 받을 수 없는 지표는 '미수집'으로 표시하고, 점수는 받은 지표만으로 12점 만점 환산(coverage 표시).
# 출력: dash/bubble_sum.json, dash/bubble_ind.json, dash/bubble_hist.json  (+ bubble/hist.json 누적, bubble/log.json)
# 입력 재사용: dash/history.json(S&P500·코스피·VIX), hl/raw_breadth.json(50일선 위 종목 비율·한국 상위 2종목 비중)
import requests, json, re, io, os, time, datetime as dt, statistics as st
import pandas as pd, numpy as np

H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36', 'Accept': '*/*'}
TODAY = dt.date.today()
LOG = []
def log(*a):
    s = ' '.join(str(x) for x in a); LOG.append(s); print(s, flush=True)
def get(url, tries=3, timeout=30, **kw):
    hd = {**H, **kw.pop('headers', {})}
    for i in range(tries):
        try:
            r = requests.get(url, headers=hd, timeout=timeout, **kw)
            if r.status_code == 200: return r
            log('HTTP', r.status_code, url[:90])
        except Exception as e: log('ERR', url[:90], str(e)[:80])
        time.sleep(3 + 3 * i)
    return None

IND = []   # 지표 행
def add(mkt, iid, title, value, unit, pts, rule, src, asof=None, note='', status='정상'):
    IND.append({'key': f'{mkt}-{iid}', 'mkt': mkt, 'id': iid, 'title': title, 'value': value, 'unit': unit, 'points': pts, 'max': 2,
                'rule': rule, 'src': src, 'asof': asof, 'note': note, 'status': status})
def miss(mkt, iid, title, rule, src, why):
    log('[미수집]', mkt, iid, why)
    IND.append({'key': f'{mkt}-{iid}', 'mkt': mkt, 'id': iid, 'title': title, 'value': None, 'unit': '', 'points': None, 'max': 2,
                'rule': rule, 'src': src, 'asof': None, 'note': why, 'status': '미수집'})
def safe(fn, mkt, iid, title, rule, src):
    try: fn()
    except Exception as e: miss(mkt, iid, title, rule, src, f'수집 실패: {str(e)[:120]}')

def pctile(series, x):  # x가 series에서 몇 백분위인지(0~100)
    s = pd.Series(series).dropna()
    return round(float((s < x).mean() * 100), 1) if len(s) else None

# ── 공통 입력 ─────────────────────────────────────────
hist = pd.DataFrame(json.load(open('dash/history.json'))); hist['date'] = pd.to_datetime(hist['date']); hist = hist.set_index('date')
try: BR = json.load(open('hl/raw_breadth.json'))
except Exception as e: BR = {'mkts': {}}; log('[주의] raw_breadth 없음', e)

def yahoo(sym, rng='10y'):
    r = get(f'https://query2.finance.yahoo.com/v8/finance/chart/{sym}?range={rng}&interval=1d')
    j = r.json()['chart']['result'][0]; q = j['indicators']['quote'][0]
    s = pd.Series(q['close'], index=pd.to_datetime(j['timestamp'], unit='s').normalize()).dropna()
    return s[~s.index.duplicated(keep='last')]

def accel(mkt, px, name):  # 지표 6: 3개월(63거래일) 수익률이 최근 10년 분포의 몇 백분위인가
    px = px.dropna(); px = px[px.index >= px.index[-1] - pd.Timedelta(days=3653)]
    r = px.pct_change(63).dropna(); now = float(r.iloc[-1]); p = pctile(r.iloc[:-1], now)
    pts = 2 if p >= 95 else 1 if p >= 85 else 0
    add(mkt, 'accel', f'가격 가속({name} 3개월 수익률)', round(now * 100, 1), '%', pts,
        '10년 분포 95백분위↑ 2점 / 85~95 1점 / 그 아래 0점', '지수 일봉', px.index[-1].strftime('%Y-%m-%d'), f'10년 중 {p}백분위')

def vol_high(mkt, px, vol, name, vname, absolute=False):  # 지표 2: 변동성 억눌림 + 신고가 근접
    px = px.dropna(); off = float(px.iloc[-1] / px.iloc[-252:].max() - 1) * 100; v = float(vol.dropna().iloc[-1])
    if absolute:   # 미국: 원 스킬 기준(VIX 절대값)
        pts = 2 if (v < 12 and off >= -5) else 1 if (12 <= v <= 15 and off >= -5) else 0
        rule = 'VIX<12 & 52주 고점 5% 이내 2점 / VIX 12~15 & 고점 근처 1점 / VIX>15 또는 고점서 10%↓ 0점'
        note = f'52주 고점 대비 {off:.1f}%'
    else:          # 한국·일본: 시장마다 변동성 수준이 달라 5년 백분위로 판정
        p = pctile(vol.dropna().iloc[-1260:-1], v)
        pts = 2 if (p <= 10 and off >= -5) else 1 if (p <= 25 and off >= -5) else 0
        rule = f'{vname} 5년 하위 10% & 52주 고점 5% 이내 2점 / 하위 25% & 고점 5% 이내 1점'
        note = f'{vname} 5년 {p}백분위 · 52주 고점 대비 {off:.1f}%'
    add(mkt, 'volhigh', f'변동성 억눌림+신고가({vname})', round(v, 2), '', pts, rule, vname, vol.dropna().index[-1].strftime('%Y-%m-%d'), note)

def breadth(mkt, name):  # 지표 5: 좁은 주도(신고가인데 50일선 위 종목이 적음)
    rows = BR.get('mkts', {}).get(mkt)
    if not rows: raise RuntimeError('raw_breadth에 이 시장 없음(52주 신고가 수집 후 생성)')
    last = rows[-1]; a = last['a50']
    px = {'US': hist['spx'], 'KR': hist['kospi']}.get(mkt)
    if px is None: px = yahoo('^N225', '2y')
    px = px.dropna(); off = float(px.iloc[-1] / px.iloc[-252:].max() - 1) * 100; newhi = off >= -5
    pts = 2 if (newhi and a < 45) else 1 if a <= 60 else 0
    add(mkt, 'breadth', f'시장 폭({name} 50일선 위 종목 비율)', a, '%', pts,
        '지수 52주 고점 5% 이내인데 50일선 위 <45% 2점 / 45~60% 1점 / 60%↑ 0점', f'{name} 구성종목 일봉(n={last["n"]})', last['d'],
        f'지수 52주 고점 대비 {off:.1f}% · 200일선 위 {last["a200"]}%' + (f' · 상위 2종목({"·".join(BR["kr_top2"]["names"])}) 시총 비중 {BR["kr_top2"]["share"]}%' if mkt == 'KR' and BR.get('kr_top2') else ''))

# ── 미국 ──────────────────────────────────────────────
def us_pc():
    j = get('https://production.dataviz.cnn.io/index/fearandgreed/graphdata').json()['put_call_options']['data']
    v = float(j[-1]['y']); d = dt.datetime.utcfromtimestamp(j[-1]['x'] / 1000).strftime('%Y-%m-%d')
    pts = 2 if v < 0.70 else 1 if v <= 0.85 else 0
    add('US', 'pc', '풋/콜 비율(5일 평균)', round(v, 3), '', pts, 'P/C<0.70 2점 / 0.70~0.85 1점 / >0.85 0점', 'CNN 공포·탐욕(CBOE 풋/콜 5일 평균)', d)
BH = {'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8', 'Accept-Language': 'en-US,en;q=0.9', 'Upgrade-Insecure-Requests': '1'}
def us_margin():
    try: return us_margin_finra()
    except Exception as e: log('FINRA 실패 → FRED 대체', str(e)[:100])
    key = os.environ.get('FRED_API_KEY', '').strip(); sid = 'BOGZ1FL663067003Q'
    j = get(f'https://api.stlouisfed.org/fred/series/observations?series_id={sid}&api_key={key}&file_type=json', tries=2).json()['observations']
    s = pd.Series({pd.Timestamp(o['date']): float(o['value']) for o in j if o['value'] not in ('.', '')}).sort_index()
    v = float(s.iloc[-1]); yoy = (v / float(s.iloc[-5]) - 1) * 100; ath = v >= s.max()
    pts = 2 if (yoy >= 20 and ath) else 1 if yoy >= 10 else 0
    add('US', 'margin', '신용융자(증권사 고객 신용) 전년비', round(yoy, 1), '%', pts, '전년비 +20%↑ & 사상 최고 2점 / +10~20% 1점 / +10% 이하 0점',
        'FRED Z.1 증권사 고객 마진 대출(FINRA 월간 자료 차단 시 대체, 분기)', s.index[-1].strftime('%Y-%m'), f'잔고 ${v/1000:,.0f}B' + (' · 사상 최고' if ath else f' · 최고치 대비 {(v/s.max()-1)*100:.1f}%') + ' · FINRA 대신 분기 자료')
def us_margin_finra():
    page = get('https://www.finra.org/rules-guidance/key-topics/margin-accounts/margin-statistics', tries=1, headers=BH).text
    links = re.findall(r'href="([^"]+?\.xlsx)"', page)
    link = next(l for l in links if 'margin' in l.lower()); link = link if link.startswith('http') else 'https://www.finra.org' + link
    x = pd.read_excel(io.BytesIO(get(link).content))
    dcol = next(c for c in x.columns if 'month' in str(c).lower()); vcol = next(c for c in x.columns if 'debit' in str(c).lower())
    s = pd.Series(pd.to_numeric(x[vcol], errors='coerce').values, index=pd.to_datetime(x[dcol].astype(str).str[:7], errors='coerce')).dropna().sort_index()
    v = float(s.iloc[-1]); yoy = (v / float(s.iloc[-13]) - 1) * 100; ath = v >= s.max()
    pts = 2 if (yoy >= 20 and ath) else 1 if yoy >= 10 else 0
    add('US', 'margin', '신용융자(FINRA 마진 부채) 전년비', round(yoy, 1), '%', pts, '전년비 +20%↑ & 사상 최고 2점 / +10~20% 1점 / +10% 이하 0점',
        'FINRA Margin Statistics', s.index[-1].strftime('%Y-%m'), f'잔고 ${v/1000:,.0f}B' + (' · 사상 최고' if ath else f' · 최고치 대비 {(v/s.max()-1)*100:.1f}%'))
def sa_ipos():   # Nasdaq API가 막히면 stockanalysis 연도별 IPO 목록
    log('Nasdaq 실패 → stockanalysis 연도별 목록'); out = []
    for y in range(TODAY.year - 5, TODAY.year + 1):
        r = get(f'https://stockanalysis.com/ipos/{y}/', tries=2, headers=BH)
        if not r: continue
        t = pd.read_html(io.StringIO(r.text))[0]; t.columns = [str(c).lower() for c in t.columns]
        dc = next(c for c in t.columns if 'date' in c); sc = next(c for c in t.columns if 'symbol' in c); nc = next(c for c in t.columns if 'name' in c); pc = next(c for c in t.columns if 'price' in c and 'ipo' in c)
        for _, x in t.iterrows():
            nm = str(x[nc]); px = pd.to_numeric(str(x[pc]).replace('$', ''), errors='coerce')
            if re.search(r'acquisition|capital corp\b|spac|merger', nm, re.I) or px == 10.0: continue
            out.append({'sym': x[sc], 'name': nm, 'price': px, 'date': pd.to_datetime(x[dc], errors='coerce')})
    return out
def us_ipo():
    rows = []; fails = 0
    for k in range(62):
        m = (pd.Timestamp(TODAY).to_period('M') - k).strftime('%Y-%m')
        r = get(f'https://api.nasdaq.com/api/ipo/calendar?date={m}', tries=1, timeout=15, headers={'Origin': 'https://www.nasdaq.com', 'Referer': 'https://www.nasdaq.com/', 'Accept': 'application/json, text/plain, */*', 'Accept-Language': 'en-US,en;q=0.9'})
        if not r:
            fails += 1
            if fails >= 3 and not rows: rows = sa_ipos(); break
            continue
        for x in ((r.json().get('data') or {}).get('priced') or {}).get('rows') or []:
            nm = x.get('companyName', ''); px = float(str(x.get('proposedSharePrice') or 'nan').replace('$', '') or 'nan')
            if re.search(r'acquisition|capital corp\b|spac|merger', nm, re.I) or px == 10.0: continue   # 스팩 제외
            rows.append({'sym': x.get('proposedTickerSymbol'), 'name': nm, 'price': px, 'date': pd.to_datetime(x.get('pricedDate'), errors='coerce')})
        time.sleep(0.4)
    df = pd.DataFrame(rows).dropna(subset=['date'])
    if len(df) < 50: raise RuntimeError(f'IPO 표본 부족 {len(df)}건')
    q = df.groupby(df['date'].dt.to_period('Q')).size(); cur = q.index.max()
    last90 = df[df['date'] >= pd.Timestamp(TODAY) - pd.Timedelta(days=91)]
    base = q[(q.index < cur) & (q.index >= cur - 20)].mean()
    rets = []
    for _, x in last90.iterrows():
        try:
            r = get(f'https://query2.finance.yahoo.com/v8/finance/chart/{x.sym}?range=6mo&interval=1d', tries=1, timeout=15)
            c = r.json()['chart']['result'][0]['indicators']['quote'][0]['close']; c = [v for v in c if v]
            if c and x.price > 0: rets.append((c[0] / x.price - 1) * 100)
        except Exception: pass
    med = st.median(rets) if rets else None; ratio = len(last90) / base if base else None
    pts = 2 if (ratio and ratio > 2 and med is not None and med >= 20) else 1 if (ratio and ratio > 1.5) else 0
    add('US', 'ipo', 'IPO 과열(최근 3개월 건수÷5년 분기평균)', round(ratio, 2) if ratio else None, '배', pts,
        '건수 5년 평균 2배↑ & 첫날 수익률 중앙값 +20%↑ 2점 / 1.5배↑ 1점', 'Nasdaq IPO 캘린더(스팩 제외)·야후 첫 종가', TODAY.isoformat(),
        f'최근 3개월 {len(last90)}건 · 5년 분기평균 {base:.1f}건 · 첫날 수익률 중앙값 ' + (f'{med:+.1f}%(n={len(rets)})' if med is not None else '미확인'))

# ── 한국 ──────────────────────────────────────────────
def freesis(obj, start='20170101'):
    body = {'dmSearch': {'tmpV40': '1000000', 'tmpV41': '1', 'tmpV1': 'D', 'tmpV45': start, 'tmpV46': f'{TODAY:%Y%m%d}', 'OBJ_NM': obj}}
    r = requests.post('https://freesis.kofia.or.kr/meta/getMetaDataList.do', json=body, headers={**H, 'Content-Type': 'application/json'}, timeout=90)
    j = r.json(); rows = j.get('ds1') or next((v for v in j.values() if isinstance(v, list)), [])
    df = pd.DataFrame(rows); df.columns = [c.upper() for c in df.columns]
    df.index = pd.to_datetime(df['TMPV1'].astype(str).str.replace(r'\D', '', regex=True), format='%Y%m%d', errors='coerce')
    s = pd.to_numeric(df['TMPV2'].astype(str).str.replace(',', ''), errors='coerce').dropna().sort_index() / 1e6   # 백만원 → 조원
    if len(s) < 500: raise RuntimeError(f'FreeSIS {obj} {len(s)}일뿐')
    return s
def kofia_long(op, field):
    import importlib.util, sys
    sp = importlib.util.spec_from_file_location('liq', 'dash/liq.py'); liq = importlib.util.module_from_spec(sp); sp.loader.exec_module(liq)
    liq.START_D = dt.date(2015, 1, 1)
    a = liq.kofia_api(op); x = liq._mil(a[field]).dropna() / 1e6   # 백만원 → 조원
    if len(x) < 400: raise RuntimeError(f'금투협 API {op} {len(x)}일뿐')
    return x
def liq_series(iid):
    d = pd.DataFrame([x for x in json.load(open('dash/liq_series.json')) if x['id'] == iid])
    return pd.Series(d['value'].values, index=pd.to_datetime(d['date'])).sort_index()
def yoy(s):
    v = float(s.iloc[-1]); prev = s[s.index <= s.index[-1] - pd.Timedelta(days=365)]
    return v, (v / float(prev.iloc[-1]) - 1) * 100
def kr_deposit():   # 원 스킬의 풋/콜(심리) 자리를 한국은 '개인 자금 유입 속도'로 대체
    try: s = kofia_long('getSecuritiesMarketTotalCapitalInfo', 'invrDpsgAmt'); src = '금융투자협회 종합통계(공공데이터포털)'
    except Exception as e:
        log('금투협 API 예탁금 실패', e)
        try: s = freesis('STATSCU0100000060BO'); src = '금융투자협회 FreeSIS 증시자금추이'
        except Exception as e: log('FreeSIS 예탁금 실패 → 대시보드 시계열', e); s = liq_series('kr_deposit'); src = '금융투자협회(대시보드 유동성 탭 시계열)'
    v, y = yoy(s); pts = 2 if y >= 50 else 1 if y >= 25 else 0
    add('KR', 'pc', '개인 자금 유입(투자자예탁금 전년비)', round(y, 1), '%', pts, '전년비 +50%↑ 2점 / +25~50% 1점 / 그 아래 0점 (풋/콜 대체)', src,
        s.index[-1].strftime('%Y-%m-%d'), f'예탁금 {v:,.1f}조원')
def kr_credit():
    full = True
    try: s = kofia_long('getGrantingOfCreditBalanceInfo', 'crdTrFingWhl'); src = '금융투자협회 종합통계(공공데이터포털)'; full = s.index[0] <= pd.Timestamp('2021-01-01')
    except Exception as e:
        log('금투협 API 신용 실패', e)
        try: s = freesis('STATSCU0100000070BO'); src = '금융투자협회 FreeSIS 신용공여 잔고추이'
        except Exception as e: log('FreeSIS 신용 실패 → 대시보드 시계열', e); s = liq_series('kr_credit'); src = '금융투자협회(대시보드 유동성 탭 시계열)'; full = False
    v, y = yoy(s); ath = v >= s.max() * 0.999 if full else None
    pts = 2 if (y >= 20 and ath) else 1 if y >= 10 else 0
    add('KR', 'margin', '신용거래융자 잔고 전년비', round(y, 1), '%', pts, '전년비 +20%↑ & 사상 최고 2점 / +10~20% 1점 / +10% 이하 0점', src,
        s.index[-1].strftime('%Y-%m-%d'), f'잔고 {v:,.1f}조원' + ((' · 사상 최고' if ath else f' · 최고치 대비 {(v/s.max()-1)*100:.1f}%') if full else f' · 받은 기간({s.index[0]:%Y-%m}~) 최고치 대비 {(v/s.max()-1)*100:.1f}%(2021년 고점 이전 자료 없음)'))
def kr_ipo():
    rows = []
    for p in range(1, 31):
        r = get(f'http://www.38.co.kr/html/fund/index.htm?o=nw&page={p}', tries=2, timeout=20)
        if not r: break
        r.encoding = 'euc-kr'
        t = next((x for x in pd.read_html(io.StringIO(r.text)) if any('신규상장일' in str(c) for c in x.columns) or x.astype(str).apply(lambda c: c.str.contains('신규상장일')).any().any()), None)
        if t is None: break
        if not any('신규상장일' in str(c) for c in t.columns):
            hdr = t.index[t.astype(str).apply(lambda c: c.str.contains('신규상장일')).any(axis=1)][0]; t.columns = t.loc[hdr].astype(str); t = t.loc[hdr + 1:]
        t.columns = [re.sub(r'\s', '', str(c)) for c in t.columns]
        nc = next(c for c in t.columns if '기업명' in c); dc = next(c for c in t.columns if '신규상장일' in c)
        pc = next(c for c in t.columns if c.startswith('공모가') and '대비' not in c); fc = next((c for c in t.columns if '첫날종가' in c), None)
        for _, x in t.iterrows():
            nm = str(x[nc])
            if '스팩' in nm or nm == 'nan': continue
            num = lambda v: pd.to_numeric(re.sub(r'[^\d.]', '', str(v)) or 'nan', errors='coerce')
            rows.append({'name': nm, 'date': pd.to_datetime(str(x[dc]).replace('/', '-'), errors='coerce'), 'ipo': num(x[pc]), 'first': num(x[fc]) if fc else np.nan})
        if rows and rows[-1]['date'] is not pd.NaT and rows[-1]['date'] < pd.Timestamp(TODAY) - pd.Timedelta(days=365 * 5 + 120): break
        time.sleep(0.5)
    if not rows: raise RuntimeError('38커뮤니케이션 신규상장 표를 받지 못함')
    df = pd.DataFrame(rows).dropna(subset=['date'])
    if len(df) < 60: raise RuntimeError(f'공모주 표본 부족 {len(df)}건')
    df['ret'] = (df['first'] / df['ipo'] - 1) * 100
    q = df.groupby(df['date'].dt.to_period('Q')); cnt = q.size(); medq = q['ret'].median(); cur = cnt.index.max()
    last90 = df[df['date'] >= pd.Timestamp(TODAY) - pd.Timedelta(days=91)]
    base = cnt[(cnt.index < cur) & (cnt.index >= cur - 20)].mean(); med = last90['ret'].median()
    hist_med = medq[(medq.index < cur) & (medq.index >= cur - 20)].dropna(); hot = med >= hist_med.quantile(0.8) if len(hist_med) >= 8 else False
    ratio = len(last90) / base if base else None
    pts = 2 if (ratio and ratio > 1.5 and hot) else 1 if ((ratio and ratio > 1.5) or hot) else 0
    add('KR', 'ipo', '공모주 과열(최근 3개월 건수÷5년 분기평균)', round(ratio, 2) if ratio else None, '배', pts,
        '건수 1.5배↑ & 첫날 수익률 중앙값이 5년 분기 상위 20% 2점 / 둘 중 하나 1점 (한국은 첫날 상한이 400%라 미국 기준 대신 상대 비교)',
        '38커뮤니케이션 신규상장(스팩 제외)', TODAY.isoformat(),
        f'최근 3개월 {len(last90)}건 · 5년 분기평균 {base:.1f}건 · 첫날 종가 수익률 중앙값 {med:+.0f}% (5년 분기 상위20% 기준 {hist_med.quantile(0.8):+.0f}%)')
def kr_vol():
    try:
        key = os.environ.get('KRX_API_KEY', '').strip()
        if not key: raise RuntimeError('KRX_API_KEY 없음')
        raise RuntimeError('VKOSPI 장기 이력 수집은 다음 단계')   # 키가 생기면 liq.py vkospi() 재사용
    except Exception as e:
        k = hist['kospi'].dropna(); rv = k.pct_change().rolling(21).std() * np.sqrt(252) * 100
        log('VKOSPI 대신 코스피 21일 실현변동성 사용:', e)
        vol_high('KR', k, rv, '코스피', '코스피 실현변동성(21일)')
        IND[-1]['note'] += ' · VKOSPI 대신 실현변동성 사용'

# ── 일본 ──────────────────────────────────────────────
def jp_vol():
    n = yahoo('^N225')
    vi = None
    for u in ('https://indexes.nikkei.co.jp/en/nkave/historical/nikkei_stock_average_vi_daily_en.csv',
              'https://indexes.nikkei.co.jp/nkave/historical/nikkei_stock_average_vi_daily_jp.csv'):
        r = get(u, tries=1, timeout=20)
        if r and len(r.content) > 5000:
            try:
                t = r.content.decode('utf-8', 'ignore') if b'Date' in r.content[:200] else r.content.decode('shift_jis', 'ignore')
                x = pd.read_csv(io.StringIO(t)); x = x[pd.to_datetime(x.iloc[:, 0], errors='coerce').notna()]
                vi = pd.Series(pd.to_numeric(x.iloc[:, 1], errors='coerce').values, index=pd.to_datetime(x.iloc[:, 0])).dropna().sort_index(); break
            except Exception as e: log('닛케이 VI 파싱 실패', e)
    if vi is not None and len(vi) > 500: vol_high('JP', n, vi, '닛케이225', '닛케이 VI')
    else:
        rv = n.pct_change().rolling(21).std() * np.sqrt(252) * 100
        vol_high('JP', n, rv, '닛케이225', '닛케이 실현변동성(21일)'); IND[-1]['note'] += ' · 닛케이 VI 자료를 받지 못해 실현변동성 사용'
    return n
def jp_margin():
    page = get('https://www.jpx.co.jp/markets/statistics-equities/margin/05.html', tries=1, timeout=20)
    links = re.findall(r'href="([^"]+\.(?:xls|xlsx))"', page.text if page else '')
    log('JPX 신용 페이지 엑셀 링크', links[:5])
    if not links: raise RuntimeError('JPX 신용거래 잔고 엑셀 링크를 찾지 못함')
    link = next((l for l in links if 'hist' in l), links[0]); link = link if link.startswith('http') else 'https://www.jpx.co.jp' + link
    raw = pd.read_excel(io.BytesIO(get(link, tries=2).content), sheet_name=None, header=None)
    for nm, t in raw.items():
        log('JPX 시트', nm, t.shape)
    t = next(iter(raw.values()))
    dates = pd.to_datetime(t.iloc[:, 0], errors='coerce')
    head = [' '.join(str(v) for v in t.iloc[:10, i].tolist()) for i in range(t.shape[1])]
    cand = [i for i, h in enumerate(head) if '金額' in h or 'Value' in h]
    tot = next((i for i, h in enumerate(head) if '合計' in h), None)
    # 합계(合計) 블록의 금액 열은 [売残 금액, 買残 금액] 순 → 합계 블록 안 두 번째 금액 열이 買残 금액
    col = [i for i in cand if tot is not None and i >= tot][1]
    body = t[dates.notna()]
    new = pd.Series(pd.to_numeric(body.iloc[:, col].astype(str).str.replace(',', ''), errors='coerce').values, index=dates[dates.notna()]).dropna()
    # JPX 파일은 최근 몇 달치뿐이라 주간 값을 저장소에 누적해 1년 시계열을 만든다
    try: acc = json.load(open('bubble/jp_margin.json'))
    except Exception: acc = {}
    acc.update({d.strftime('%Y-%m-%d'): float(v) for d, v in new.items()}); json.dump(dict(sorted(acc.items())), open('bubble/jp_margin.json', 'w'))
    s = pd.Series({pd.Timestamp(k): v for k, v in acc.items()}).sort_index() / 1e6   # 백만엔 → 조엔
    span = (s.index[-1] - s.index[0]).days
    if span < 360:
        miss('JP', 'margin', '신용 매수잔고(금액) 전년비', '전년비 +20%↑ & 사상 최고 2점', 'JPX 信用取引現在高(주간)',
             f'JPX 파일이 최근 {len(s)}주치뿐 — 매주 누적 중, 1년이 차면 자동 채점(현재 {s.iloc[-1]:.2f}조엔, {s.index[-1].date()})')
        return
    v, y = yoy(s); ath = v >= s.max() * 0.999
    pts = 2 if (y >= 20 and ath) else 1 if y >= 10 else 0
    add('JP', 'margin', '신용 매수잔고(금액) 전년비', round(y, 1), '%', pts, '전년비 +20%↑ & 사상 최고 2점 / +10~20% 1점 / +10% 이하 0점', 'JPX 信用取引現在高(주간)',
        s.index[-1].strftime('%Y-%m-%d'), f'잔고 {v:.2f}조엔' + (' · 누적 기간 최고' if ath else f' · 누적 기간 최고치 대비 {(v/s.max()-1)*100:.1f}%'))
def main():
    # 미국
    safe(us_pc, 'US', 'pc', '풋/콜 비율(5일 평균)', 'P/C<0.70 2점', 'CNN')
    safe(lambda: vol_high('US', hist['spx'], hist['vix'], 'S&P500', 'VIX', absolute=True), 'US', 'volhigh', '변동성 억눌림+신고가(VIX)', '', 'VIX')
    safe(us_margin, 'US', 'margin', '신용융자(FINRA 마진 부채) 전년비', '전년비 +20%↑ & 사상 최고 2점', 'FINRA')
    safe(us_ipo, 'US', 'ipo', 'IPO 과열', '건수 2배↑ & 첫날 +20%↑ 2점', 'Nasdaq IPO')
    safe(lambda: breadth('US', 'S&P500·나스닥100'), 'US', 'breadth', '시장 폭', '', '구성종목')
    safe(lambda: accel('US', hist['spx'], 'S&P500'), 'US', 'accel', '가격 가속', '', '지수')
    # 한국
    safe(kr_deposit, 'KR', 'pc', '개인 자금 유입(예탁금 전년비)', '+50%↑ 2점', 'FreeSIS')
    safe(kr_vol, 'KR', 'volhigh', '변동성 억눌림+신고가', '', '코스피')
    safe(kr_credit, 'KR', 'margin', '신용거래융자 잔고 전년비', '+20%↑ & 사상 최고 2점', 'FreeSIS')
    safe(kr_ipo, 'KR', 'ipo', '공모주 과열', '', '38커뮤니케이션')
    safe(lambda: breadth('KR', '시총 3천억↑ 국내'), 'KR', 'breadth', '시장 폭', '', '네이버 일봉')
    safe(lambda: accel('KR', hist['kospi'], '코스피'), 'KR', 'accel', '가격 가속', '', '지수')
    # 일본
    n = None
    try: n = jp_vol()
    except Exception as e: miss('JP', 'volhigh', '변동성 억눌림+신고가', '', '닛케이', f'수집 실패: {e}')
    miss('JP', 'pc', '심리(풋/콜 대체)', '', 'JPX', '일본 개인 심리 지표의 무료 일별 원천 없음 — 신용 매수잔고(지표 3)가 대신 반영')
    safe(jp_margin, 'JP', 'margin', '신용 매수잔고 전년비', '+20%↑ & 사상 최고 2점', 'JPX')
    miss('JP', 'ipo', 'IPO 과열', '', '-', '일본 IPO 첫날 수익률의 무료 정형 원천 미확보 — 정성 점검')
    safe(lambda: breadth('JP', '닛케이225'), 'JP', 'breadth', '시장 폭', '', '구성종목')
    safe(lambda: accel('JP', n if n is not None else yahoo('^N225'), '닛케이225'), 'JP', 'accel', '가격 가속', '', '지수')

    # 정성 가점(수동): bubble/qual.json = [{"mkt":"KR","item":"사회 확산","pts":1,"evidence":"...","date":"YYYY-MM-DD"}]
    try: qual = json.load(open('bubble/qual.json'))
    except Exception: qual = []
    phases = [(4, '정상', '100%'), (7, '주의', '70~80%'), (9, '위험 상승', '50~70%'), (12, '도취', '40~50%'), (15, '임계', '20~30%')]
    names = {'US': '미국', 'KR': '한국', 'JP': '일본'}; summ = []
    for m in ('US', 'KR', 'JP'):
        got = [x for x in IND if x['mkt'] == m and x['points'] is not None]
        raw = sum(x['points'] for x in got); mx = 2 * len(got)
        s12 = round(raw / mx * 12, 1) if mx else None
        q = min(3, sum(int(x.get('pts', 0)) for x in qual if x.get('mkt') == m))
        tot = None if s12 is None else round(s12 + q, 1)
        ph = next((p for p in phases if tot is not None and tot <= p[0] + 0.49), phases[-1])
        summ.append({'mkt': m, 'name': names[m], 'score': tot, 'quant': s12, 'qual': q, 'raw': raw, 'raw_max': mx, 'n_ok': len(got), 'n_all': 6,
                     'phase': ph[1] if tot is not None else '자료 부족', 'budget': ph[2] if tot is not None else '-', 'asof': TODAY.isoformat()})
    # 누적 이력
    try: H_ = json.load(open('bubble/hist.json'))
    except Exception: H_ = []
    H_ = [x for x in H_ if x['date'] != TODAY.isoformat()] + [{'date': TODAY.isoformat(), **{s['mkt']: s['score'] for s in summ}}]
    json.dump(H_[-1500:], open('bubble/hist.json', 'w'), ensure_ascii=False, indent=0)
    long = [{'date': x['date'], 'mkt': names[m], 'score': x.get(m)} for x in H_ for m in ('US', 'KR', 'JP') if x.get(m) is not None]
    json.dump(summ, open('dash/bubble_sum.json', 'w'), ensure_ascii=False, indent=1)
    json.dump([{**x, 'mkt_name': names[x['mkt']]} for x in IND], open('dash/bubble_ind.json', 'w'), ensure_ascii=False, indent=1)
    json.dump(long, open('dash/bubble_hist.json', 'w'), ensure_ascii=False)
    json.dump({'at': dt.datetime.utcnow().isoformat() + 'Z', 'log': LOG}, open('bubble/log.json', 'w'), ensure_ascii=False, indent=1)
    for s in summ: log(s)

if __name__ == '__main__':
    main()
