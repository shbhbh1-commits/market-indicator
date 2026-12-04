# 피어앤그리드 오실레이터(코랩 분석기 v3의 calc_fear_greed와 같은 식): 코스피·코스닥·다우·나스닥 → dash/fg_osc.json
# F&G = 평균(모멘텀[125일선 대비, 1년 최소최대 정규화], RSI14, 100-변동성[20일 표준편차, 1년 정규화], 52주 위치)
# EMA20, 오실레이터 = (EMA5 − EMA20)/100
import json, time, datetime as dt, requests, pandas as pd, numpy as np
H = {'User-Agent': 'Mozilla/5.0'}
MK = [('kospi', '코스피', '^KS11'), ('kosdaq', '코스닥', '^KQ11'), ('dow', '다우', '^DJI'), ('nasdaq', '나스닥', '^IXIC')]
def yahoo(t):
    p1 = int(pd.Timestamp('2018-01-01').timestamp()); p2 = int(time.time()) + 86400
    for k in range(4):
        try:
            j = requests.get(f'https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1={p1}&period2={p2}&interval=1d', headers=H, timeout=30).json()['chart']['result'][0]
            s = pd.Series(j['indicators']['quote'][0]['close'], index=pd.to_datetime(j['timestamp'], unit='s').normalize(), dtype='float64').dropna()
            s = s[~s.index.duplicated(keep='last')]
            m = j.get('meta', {})
            if m.get('regularMarketPrice') and m.get('regularMarketTime'):
                d = pd.to_datetime(m['regularMarketTime'], unit='s').normalize()
                if d >= s.index[-1]: s.loc[d] = float(m['regularMarketPrice'])
            return s.sort_index()
        except Exception as e:
            err = e; time.sleep(2 + k)
    raise RuntimeError(f'{t}: {err}')
def _mm(s, w):
    lo = s.rolling(w, min_periods=w // 2).min(); hi = s.rolling(w, min_periods=w // 2).max()
    return ((s - lo) / (hi - lo).replace(0, np.nan) * 100).clip(0, 100)
def rsi(p, n=14):
    d = p.diff(); g = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); l = (-d).clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    return (100 - 100 / (1 + g / l.replace(0, np.nan))).fillna(50)
US_SECT = ['XLK','XLF','XLV','XLY','XLP','XLE','XLI','XLB','XLU','XLRE','XLC','SMH','IWM','RSP']
def breadth(tickers):
    ser = {}
    for t in tickers:
        try: ser[t] = yahoo(t)
        except Exception: pass
        time.sleep(0.3)
    df = pd.DataFrame(ser).ffill()
    df = df.loc[:, df.notna().sum() >= 130]
    ma = df.rolling(20, min_periods=10).mean(); v = df.notna() & ma.notna()
    return (df > ma).where(v).sum(axis=1) / v.sum(axis=1).replace(0, np.nan) * 100, df.shape[1]
def fg(p, br=None):
    o = pd.DataFrame(index=p.index)
    o['m'] = _mm(p / p.rolling(125, min_periods=60).mean() * 100, 252)
    o['r'] = rsi(p, 14)
    o['v'] = 100 - _mm(p.pct_change().rolling(20, min_periods=10).std(), 252)
    lo = p.rolling(252, min_periods=120).min(); hi = p.rolling(252, min_periods=120).max()
    o['h'] = ((p - lo) / (hi - lo).replace(0, np.nan) * 100).clip(0, 100)
    cols = ['m', 'r', 'v', 'h']
    if br is not None:
        o['b'] = br.reindex(o.index).ffill().clip(0, 100); cols.append('b')
    o['fg'] = o[cols].mean(axis=1)
    o['ema'] = o.fg.ewm(span=20, adjust=False).mean()
    o['osc'] = (o.fg.ewm(span=5, adjust=False).mean() - o.ema) / 100
    o['idx'] = p
    return o
out = {'generated': dt.datetime.now(dt.timezone.utc).strftime('%FT%TZ'), 'method': '코랩 분석기 v3 calc_fear_greed: 모멘텀·RSI·변동성(역)·52주 위치·브레스(업종 ETF 중 20일선 위 비율) 평균, EMA20, 오실레이터=(EMA5−EMA20)/100', 'markets': []}
BR = {}
try: BR['kr'] = breadth(list(json.load(open('dash/fg_kr_etf.json')).values()))
except Exception as e: BR['kr'] = (None, 0)
try: BR['us'] = breadth(US_SECT)
except Exception as e: BR['us'] = (None, 0)
for k, nm, t in MK:
    try:
        br, nb = BR['kr' if k in ('kospi', 'kosdaq') else 'us']
        o = fg(yahoo(t), br).dropna(subset=['fg']).tail(260)
        L = o.iloc[-1]; P = o.iloc[-2]
        rows = [[d.strftime('%Y-%m-%d'), round(r.idx, 2), round(r.fg, 1), round(r.ema, 1), round(r.osc, 4)] for d, r in o.iterrows()]
        sig = '과열(80 이상)' if L.fg >= 80 else '공포(20 이하)' if L.fg <= 20 else ('오실레이터 상승 전환' if L.osc > 0 >= P.osc else '오실레이터 하락 전환' if L.osc < 0 <= P.osc else ('상승 국면' if L.osc > 0 else '하락 국면'))
        out['markets'].append({'id': k, 'name': nm, 'ticker': t, 'asof': rows[-1][0], 'idx': rows[-1][1], 'fg': rows[-1][2], 'ema': rows[-1][3], 'osc': rows[-1][4],
                               'fg_5d': round(float(o.fg.iloc[-6]), 1), 'osc_max_1y': round(float(o.osc.max()), 4), 'osc_min_1y': round(float(o.osc.min()), 4), 'signal': sig,
                               'parts': {'모멘텀': round(L.m, 1), 'RSI': round(L.r, 1), '변동성(역)': round(L.v, 1), '52주 위치': round(L.h, 1), **({'브레스': round(L.b, 1)} if 'b' in o else {})}, 'breadth_n': nb, 'rows': rows})
    except Exception as e:
        out['markets'].append({'id': k, 'name': nm, 'ticker': t, 'error': str(e)[:150]})
json.dump(out, open('dash/fg_osc.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print({m['name']: (m.get('fg'), m.get('ema'), m.get('osc'), m.get('signal'), m.get('error')) for m in out['markets']})
