"""Does ranking Winston-quality stocks by the TrendsAI v3 probability add anything?

Monthly rebalance, out-of-sample years only (2022 onward).  Three portfolios drawn from the
same pool (stocks with a Winston score >= 70 in the snapshot):
  * v3 top N         - the N pool stocks with the highest v3 bullish probability, equal weight
  * pool equal-weight - every pool stock, equal weight (the plain quality screen)
  * random N         - N random pool stocks (average of many draws): the fair control for the ranking
plus SPY as a market reference.  Signals use data up to the rebalance close and are held to the
next rebalance close.  Costs: trends_ai.COST per side on traded weight.

Caveat that cannot be removed here: the pool is chosen from TODAY's Winston scores, so it is
biased towards stocks that have done well.  That bias is the same for all three portfolios, so
the v3-vs-random comparison is the clean test; the absolute returns are flattered.

  python scripts\\backtest_v3_portfolio.py [--top 15] [--min-score 70] [--prices DIR] [--winston FILE]
"""
from pathlib import Path
import argparse, json, sys
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import trends_ai as T


def load_frames(prices_dir):
    frames = {}
    for f in sorted(Path(prices_dir).glob('*.json')):
        d = json.loads(f.read_text())
        df = T._frame(d['rows'])
        if len(df) > 400: frames[d['symbol']] = df
    return frames


def pool_symbols(winston_file, min_score):
    d = json.loads(Path(winston_file).read_text())
    return [r[0] for r in d['rows'] if r[1] is not None and r[1] >= min_score and r[2]]


def month_ends(index):
    s = pd.Series(index, index=index)
    return [pd.Timestamp(x) for x in s.groupby([index.year, index.month]).max().values]


def stats(r):
    r = r.dropna()
    if len(r) < 3: return {}
    eq = (1 + r).cumprod(); yrs = len(r) / 12
    dd = (eq / eq.cummax() - 1).min()
    return {'cagr': float(eq.iloc[-1] ** (1 / yrs) - 1), 'vol': float(r.std() * np.sqrt(12)),
            'sharpe': float(r.mean() / r.std() * np.sqrt(12)) if r.std() > 0 else None,
            'maxDrawdown': float(dd), 'total': float(eq.iloc[-1] - 1), 'months': int(len(r))}


def run(prices_dir, winston_file, top=15, min_score=70, horizon=30, draws=500, seed=7):
    frames = load_frames(prices_dir)
    pool = [s for s in pool_symbols(winston_file, min_score) if s in frames]
    bench = frames.get('SPY')
    feats = {}; labels = {}
    for s, df in frames.items():
        X, y = T.v3_frame(df, horizon); feats[s] = X; labels[s] = y
    data = pd.concat([feats[s].assign(y=labels[s], sym=s) for s in frames]).dropna(subset=T.V3_FEATURES)
    data = data[data.index >= pd.Timestamp(T.WFO_START, 1, 1)]
    closes = pd.DataFrame({s: frames[s]['close'] for s in pool}).sort_index()
    ends = [d for d in month_ends(closes.index) if d >= pd.Timestamp(T.FIRST_TEST, 1, 1)]
    rng = np.random.default_rng(seed)
    rows = []; prev = {'v3': {}, 'pool': {}}
    model_year = None; model = None
    for a, b in zip(ends[:-1], ends[1:]):
        if a.year != model_year:
            cut = pd.Timestamp(a.year, 1, 1) - pd.Timedelta(days=int(horizon * 1.5) + 10)
            tr = data[(data.index < cut) & data['y'].notna()].iloc[::5]
            model = T._classifier(); model.fit(tr[T.V3_FEATURES], tr['y']); model_year = a.year
        at = data[(data.index == a) & data['sym'].isin(pool)]
        if len(at) < top: continue
        prob = pd.Series(model.predict_proba(at[T.V3_FEATURES])[:, 1], index=at['sym'].values)
        ret = (closes.loc[b] / closes.loc[a] - 1).reindex(prob.index).dropna()
        prob = prob.reindex(ret.index)
        if len(ret) < top: continue
        pick = prob.nlargest(top).index
        w_v3 = pd.Series(1 / top, index=pick); w_pool = pd.Series(1 / len(ret), index=ret.index)
        def cost(w, p):
            names = set(w.index) | set(p)
            return T.COST * sum(abs(w.get(n, 0) - p.get(n, 0)) for n in names)
        r_v3 = float((w_v3 * ret[pick]).sum()) - cost(w_v3, prev['v3'])
        r_pool = float(ret.mean()) - cost(w_pool, prev['pool'])
        prev = {'v3': w_v3.to_dict(), 'pool': w_pool.to_dict()}
        rnd = np.mean([ret.iloc[rng.choice(len(ret), top, replace=False)].mean() for _ in range(draws)])
        r_rnd = float(rnd) - 2 * T.COST * 0.6          # random picks turn over ~60% a month; charge it
        r_spy = float(bench['close'].loc[b] / bench['close'].loc[a] - 1) if bench is not None else np.nan
        rows.append({'date': b, 'v3': r_v3, 'pool': r_pool, 'random': r_rnd, 'spy': r_spy,
                     'v3Hit': float(ret[pick].mean() > ret.mean())})
    df = pd.DataFrame(rows).set_index('date')
    ex = df['v3'] - df['random']
    t = float(ex.mean() / ex.std() * np.sqrt(len(ex))) if ex.std() > 0 else None
    by_year = df[['v3', 'pool', 'random', 'spy']].groupby(df.index.year).apply(lambda g: (1 + g).prod() - 1)
    return {'pool': len(pool), 'top': top, 'months': len(df),
            'from': str(df.index.min().date()), 'to': str(df.index.max().date()),
            'v3': stats(df['v3']), 'poolEqualWeight': stats(df['pool']), 'randomN': stats(df['random']), 'spy': stats(df['spy']),
            'v3BeatsRandomMonths': float((ex > 0).mean()), 'v3MinusRandomMonthly': float(ex.mean()), 'tStat': t,
            'v3BeatsPoolMonths': float((df['v3'] > df['pool']).mean()),
            'byYear': {int(k): {c: float(v) for c, v in r.items()} for k, r in by_year.iterrows()}}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--top', type=int, default=15); ap.add_argument('--min-score', type=float, default=70)
    ap.add_argument('--prices', default=str(T.OUT / 'prices'))
    ap.add_argument('--winston', default=None)
    a = ap.parse_args(argv)
    wf = a.winston or sorted((T.RUNTIME / 'winston').glob('winston-scores-*.json'))[-1]
    res = run(a.prices, wf, a.top, a.min_score)
    out = Path(wf).parent / 'backtest-v3-portfolio.json'
    try: out.write_text(json.dumps(res, indent=1))
    except OSError: pass
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
