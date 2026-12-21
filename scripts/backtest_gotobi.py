"""Backtest of the Gotobi USD/JPY rule. Research only: no orders, no broker.
Rules frozen before running (same as hub_gotobi.py): SELL at the 09:55 Tokyo bar open, stop 12 pips above, close at the 10:30 bar open.
Data: HistData one-minute BID bars. Stamps are New York wall time WITH daylight saving (the week opens at 17:00 in every season), so they are converted with the America/New_York zone. Checked: the Tokyo-open volatility spike lands on 00:00 UTC in winter and summer. A short is entered at the bid and bought back at the ask, so cost = spread + slippage,
applied as a flat number of pips (grid below). The stop triggers when bid-high + spread reaches the stop.
Holidays from the jpholiday package, plus 31 Dec and 1-3 Jan bank closures.
    python backtest_gotobi.py RAW_DIR OUT_DIR
"""
import sys, zipfile, io, json, datetime as dt
from pathlib import Path
import numpy as np, pandas as pd
import jpholiday

RAW, OUT = Path(sys.argv[1]), Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
PIP = 0.01; STOP = 12.0
import os
COSTS = [0.5, 1.0, 1.5, 2.0]; COMMISSION = float(os.environ.get('GOTOBI_COMM', 0.7))   # commission in pips; 0 for an IC Markets Standard account
rng = np.random.default_rng(20261120)


def load():
    frames = []
    for z in sorted(RAW.glob('USDJPY-*.zip')):
        with zipfile.ZipFile(z) as zf:
            name = next(n for n in zf.namelist() if n.endswith('.csv') or n.endswith('.txt'))
            df = pd.read_csv(io.BytesIO(zf.read(name)), sep=';', header=None, names=['t', 'o', 'h', 'l', 'c', 'v'])
        frames.append(df)
    df = pd.concat(frames).drop_duplicates('t')
    ts = pd.to_datetime(df['t'], format='%Y%m%d %H%M%S').dt.tz_localize('America/New_York', ambiguous='NaT', nonexistent='NaT')
    df['ts'] = ts.dt.tz_convert('UTC').dt.tz_localize(None)
    df = df.dropna(subset=['ts']).set_index('ts').sort_index()
    return df[~df.index.duplicated()]


def biz(d):
    return d.weekday() < 5 and not jpholiday.is_holiday(d) and (d.month, d.day) not in ((12, 31), (1, 1), (1, 2), (1, 3))


def gotobi(year, month):
    last = (dt.date(year + (month == 12), month % 12 + 1, 1) - dt.timedelta(days=1)).day
    out = set()
    for day in (5, 10, 15, 20, 25, 30 if last >= 30 else last):
        d = dt.date(year, month, day)
        while not biz(d): d -= dt.timedelta(days=1)
        out.add(d)
    return out


def trade_day(df, d):
    """Gross pips for a short on Tokyo date d, or None if the minutes are missing. Spread is added by the caller."""
    t_in = pd.Timestamp(dt.datetime(d.year, d.month, d.day, 9, 55) - dt.timedelta(hours=9))   # 09:55 JST -> 00:55 UTC (JST = UTC+9, no DST)
    t_out = t_in + pd.Timedelta(minutes=35)
    if t_in not in df.index or t_out not in df.index: return None
    seg = df.loc[t_in:t_out - pd.Timedelta(minutes=1)]
    return t_in, float(df.at[t_in, 'o']), float(df.at[t_out, 'o']), seg


def run_days(df, days, spread):
    rows = []
    for d in days:
        r = trade_day(df, d)
        if r is None: continue
        t_in, entry, exit_, seg = r
        stop = entry + STOP * PIP
        hit = seg[(seg['h'] + spread * PIP) >= stop]
        if len(hit):
            b = hit.iloc[0]; px = max(stop, b['o'] + spread * PIP) if b['o'] + spread * PIP >= stop else stop
            gross = (entry - px) / PIP; how = 'stop'
        else:
            gross = (entry - (exit_ + spread * PIP)) / PIP; how = 'time'      # buy back at the ask
        rows.append((d, gross, how, entry))
    return pd.DataFrame(rows, columns=['date', 'net_before_commission', 'exit', 'entry']).set_index('date')


def stats(x):
    n = len(x)
    if n < 3: return {}
    m, s = x.mean(), x.std(ddof=1)
    return {'trades': n, 'meanPips': m, 'tStat': m / (s / np.sqrt(n)), 'winRate': float((x > 0).mean()), 'totalPips': float(x.sum())}


df = load()
_r = (df['h'] - df['l']) * 100
_sp = {k: _r[df.index.month.isin(m)].groupby([df.index[df.index.month.isin(m)].hour, df.index[df.index.month.isin(m)].minute]).mean() for k, m in (('winter', [12, 1, 2]), ('summer', [6, 7, 8]))}
ALIGN = {k: {'00:00': float(v.get((0, 0), np.nan)), '23:00': float(v.get((23, 0), np.nan)), '01:00': float(v.get((1, 0), np.nan))} for k, v in _sp.items()}
first, last = df.index[0].date(), df.index[-1].date()
all_days = [first + dt.timedelta(days=i) for i in range((last - first).days + 1)]
bdays = [d for d in all_days if biz(d) and d > first + dt.timedelta(days=5) and d < last]
goto = sorted(set().union(*[gotobi(y, m) for y in range(first.year, last.year + 1) for m in range(1, 13)]) & set(bdays))
normal = [d for d in bdays if d not in set(goto)]
res = {'alignmentRangePips': ALIGN, 'data': {'from': str(first), 'to': str(last), 'bars': len(df), 'gotobiDays': len(goto), 'normalDays': len(normal)}, 'byCost': {}}
for c in COSTS:
    g = run_days(df, goto, c)['net_before_commission']
    n = run_days(df, normal, c)['net_before_commission']
    res['byCost'][str(c)] = {'gotobi': stats(g), 'gotobiAfterCommission': stats(g - COMMISSION), 'normalDays': stats(n)}
# headline: 1.0 pip cost plus 0.7 commission
c0 = float(os.environ.get('GOTOBI_SPREAD', 1.0))   # spread + slippage in pips
G = run_days(df, goto, c0); N = run_days(df, normal, c0)
net = G['net_before_commission'] - COMMISSION
res['headlineCostPips'] = c0 + COMMISSION
res['stopRate'] = float((G['exit'] == 'stop').mean())
res['byYear'] = {str(y): stats(net[[d.year == y for d in net.index]]) for y in range(first.year, last.year + 1)}
res['halves'] = {'2019-2022': stats(net[[d.year <= 2022 for d in net.index]]), '2023-2026': stats(net[[d.year >= 2023 for d in net.index]])}
# random calendars: same number of days from all other business days (and from all days incl. gotobi), 10,000 draws, mean net pips
Nn = N['net_before_commission'] - COMMISSION
pool = Nn.values
k = len(net)
draws = np.array([rng.choice(pool, k, replace=False).mean() for _ in range(10000)])
res['randomCalendars'] = {'draws': 10000, 'meanOfMeans': float(draws.mean()), 'best': float(draws.max()), 'p95': float(np.percentile(draws, 95)), 'gotobiMean': float(net.mean()),
                          'shareBeatingGotobi': float((draws >= net.mean()).mean())}
# placebo: shift the calendar by -2..+2 business days
sh = {}
for k_ in (-2, -1, 1, 2):
    days = []
    for d in goto:
        x = d; step = 1 if k_ > 0 else -1
        for _ in range(abs(k_)):
            x += dt.timedelta(days=step)
            while not biz(x): x += dt.timedelta(days=step)
        days.append(x)
    s = run_days(df, [x for x in days if x < last], c0)['net_before_commission'] - COMMISSION
    sh[str(k_)] = stats(s)
res['shifted'] = sh
# account simulation: GBP, risk 0.5% of equity per trade over stop+costs, compounding; and the proposed 500x on 100 GBP
def account(netpips, start, risk=None, lev=None, gbpjpy=200.0, spread_pips=1.7):
    eq = start; peak = start; mdd = 0; ruin = None; path = []
    for d, p in netpips.items():
        entry_jpy = 150.0
        if risk is not None:
            units = risk * eq * gbpjpy / ((STOP + spread_pips) * PIP)
        else:
            units = lev * eq * gbpjpy / entry_jpy          # notional = leverage x equity (in USD units)
        pnl = units * p * PIP / gbpjpy
        eq += pnl
        if eq <= 0 and ruin is None: ruin = str(d); eq = 0
        peak = max(peak, eq); mdd = max(mdd, 1 - eq / peak if peak else 0); path.append(eq)
        if eq == 0: break
    return {'endEquity': eq, 'maxDrawdown': mdd, 'ruinDate': ruin}
res['account'] = {'risk0.5pct_1000GBP': account(net, 1000.0, risk=.005), 'leverage500_100GBP': account(net, 100.0, lev=500),
                  'leverage50_100GBP': account(net, 100.0, lev=50), 'leverage10_100GBP': account(net, 100.0, lev=10)}
# worst runs
l = (net < 0).astype(int).values; run = best = 0
for v in l:
    run = run + 1 if v else 0; best = max(best, run)
res['longestLosingStreak'] = best
res['worstTradePips'] = float(net.min())
net.to_csv(OUT / 'gotobi-trades-net-pips.csv', header=['netPips'])
pd.DataFrame({'netPips': net, 'entry': G['entry'], 'exit': G['exit']}).to_csv(OUT / 'gotobi-trades.csv')
(OUT / 'summary.json').write_text(json.dumps(res, indent=1, default=float))
print(json.dumps(res, indent=1, default=float))
