"""Rebuilds the figures in quant/factsheet.html (and the 'since the rules were fixed' line on the home page)
from data/quant/returns.csv, which is net of a one-day lag and estimated costs. Run after quant_compute.py."""
import csv, datetime as dt, json, math, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXED = "2026-06-18"          # last change to quant/strategy.py; everything after this date is out of sample
CRISES = [("Global financial crisis", "2008-09-01", "2008-11-20"), ("Euro debt crisis", "2011-07-07", "2011-10-03"),
          ("China and oil", "2015-08-10", "2016-02-11"), ("Late 2018 sell-off", "2018-10-03", "2018-12-24"),
          ("Covid crash", "2020-02-19", "2020-03-23"), ("Inflation and rate rises", "2022-01-03", "2022-10-14"),
          ("Tariff shock", "2025-02-19", "2025-04-08")]
MON = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def mean(x): return sum(x) / len(x)
def sd(x): m = mean(x); return math.sqrt(sum((v - m) ** 2 for v in x) / (len(x) - 1))
def tot(x):
    n = 1.0
    for v in x: n *= 1 + v
    return n - 1
def cov(a, b): ma, mb = mean(a), mean(b); return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (len(a) - 1)
def mdd(x):
    n, pk, w = 1.0, 0.0, 0.0
    for v in x:
        n *= 1 + v; pk = max(pk, n); w = min(w, n / pk - 1)
    return w
def pc(v, d=1, plus=False):
    s = f"{abs(v) * 100:.{d}f}%"; z = float(f"{abs(v) * 100:.{d}f}") == 0
    return s if z else ("−" if v < 0 else "+" if plus else "") + s
def num(v): return ("−" if v < 0 else "") + f"{abs(v):.2f}"
def day(s): d = dt.date.fromisoformat(s); return f"{d.day} {MON[d.month - 1]} {d.year}"


def stats(x, cash=None):
    """Sharpe and Sortino are measured above the return on cash."""
    e = [a - b for a, b in zip(x, cash)] if cash else x
    ann = (1 + tot(x)) ** (252 / len(x)) - 1; down = math.sqrt(sum(min(v, 0) ** 2 for v in e) / len(e)) * math.sqrt(252); m = mdd(x)
    return dict(ann=ann, vol=sd(x) * math.sqrt(252), sharpe=mean(e) / sd(e) * math.sqrt(252), sortino=mean(e) * 252 / down, mdd=m, calmar=ann / -m)


def months(D, X):
    out = {}
    for d, v in zip(D, X): out.setdefault(d[:7], []).append(v)
    return {k: tot(v) for k, v in out.items()}


def shade(v):
    a = min(abs(v) / .12, 1) * .62 + (.06 if abs(v) >= .0005 else 0)
    return f"background:rgba({'17,138,94' if v >= 0 else '194,138,44'},{a:.2f})"


def build():
    R = [r for r in csv.DictReader(open(ROOT / "data/quant/returns.csv")) if r["date"] >= "2008-01-01"]
    D = [r["date"] for r in R]; A = [float(r["v5c"]) for r in R]; B = [float(r["spy"]) for r in R]; C = [float(r["cash"]) for r in R]
    k = next(i for i, d in enumerate(D) if d >= FIXED); last = D[-1]; F = {}
    mA, mB = months(D, A), months(D, B); ms = sorted(mA)
    up = [m for m in ms if mB[m] > 0]; dn = [m for m in ms if mB[m] <= 0]
    a, b = stats(A, C), stats(B, C)
    beta = cov(A, B) / cov(B, B)
    F["asof"] = day(last)
    F["facts"] = "".join(f"<div><span>{t}</span><b>{x}</b><small>S&amp;P 500: {y}</small></div>" for t, x, y in [
        ("Annual return", pc(a["ann"]), pc(b["ann"])), ("Sharpe ratio", num(a["sharpe"]), num(b["sharpe"])),
        ("Volatility", pc(a["vol"]), pc(b["vol"])), ("Maximum drawdown", pc(a["mdd"]), pc(b["mdd"]))])
    upc = mean([mA[m] for m in up]) / mean([mB[m] for m in up]); dnc = mean([mA[m] for m in dn]) / mean([mB[m] for m in dn])
    rows = [("Sortino ratio", num(a["sortino"]), num(b["sortino"])), ("Return over maximum drawdown", num(a["calmar"]), num(b["calmar"])),
            ("Months with a gain", pc(sum(v > 0 for v in mA.values()) / len(ms), 0), pc(len(up) / len(ms), 0)),
            ("Best month", pc(max(mA.values())), pc(max(mB.values()))), ("Worst month", pc(min(mA.values())), pc(min(mB.values()))),
            ("Average month when the S&amp;P 500 rose", pc(mean([mA[m] for m in up])), pc(mean([mB[m] for m in up]))),
            ("Average month when the S&amp;P 500 fell", pc(mean([mA[m] for m in dn])), pc(mean([mB[m] for m in dn])))]
    F["stats"] = "".join(f'<tr><td>{t}</td><td class="k">{x}</td><td>{y}</td></tr>' for t, x, y in rows)
    F["rel"] = (f"<div><dt>Beta to the S&amp;P 500</dt><dd>{num(beta)}</dd></div><div><dt>Correlation, daily</dt><dd>{num(cov(A, B) / sd(A) / sd(B))}</dd></div>"
                f"<div><dt>Upside capture</dt><dd>{upc * 100:.0f}%</dd></div><div><dt>Downside capture</dt><dd>{dnc * 100:.0f}%</dd></div>")
    # out of sample
    oa, ob = A[k:], B[k:]; ta, tb = tot(oa), tot(ob)
    F["oosfacts"] = (f'<div><span>v5c</span><b>{pc(ta, 1, True)}</b><small>after estimated costs</small></div><div><span>S&amp;P 500, sterling</span><b>{pc(tb, 1, True)}</b><small>same dates</small></div>'
                     f'<div><span>Deepest fall</span><b>{pc(mdd([0] + oa))}</b><small>S&amp;P 500: {pc(mdd([0] + ob))}</small></div><div><span>Trading days</span><b>{len(oa)}</b><small>to {day(last)}</small></div>')
    lead = "ahead of" if ta > tb else "behind"
    F["ooshome"] = f'<b>{pc(ta, 1, True)}</b> against {pc(tb, 1, True)} for the S&amp;P 500, {day(FIXED)} to {day(last)}'
    F["ooslead"] = f"By {day(last)} v5c was {abs(ta - tb) * 100:.1f} points {lead} the S&amp;P 500."
    ia, ib, na, nb = [0.0], [0.0], 1, 1
    for x, y in zip(oa, ob): na *= 1 + x; nb *= 1 + y; ia.append(round((na - 1) * 100, 2)); ib.append(round((nb - 1) * 100, 2))
    # monthly table
    h = []
    for y in range(int(D[-1][:4]), 2007, -1):
        ys = [m for m in ms if m[:4] == str(y)]; c = "".join((f'<td style="{shade(mA[f"{y}-{i:02d}"])}">{pc(mA[f"{y}-{i:02d}"])[:-1]}</td>' if f"{y}-{i:02d}" in mA else "<td></td>") for i in range(1, 13))
        va, vb = tot([mA[m] for m in ys]), tot([mB[m] for m in ys]); h.append(f'<tr><th scope="row">{y}</th>{c}<td class="yr">{pc(va)[:-1]}</td><td class="yb">{pc(vb)[:-1]}</td></tr>')
    F["monthly"] = "".join(h)
    # home page: one square per month, years across, January at the top
    yrs = list(range(2008, int(D[-1][:4]) + 1)); cells = []
    for m in ms:
        yy, mm = int(m[:4]) - 2008, int(m[5:]) - 1; v = mA[m]; al = .16 + min(abs(v) / .12, 1) * .84
        cells.append(f'<rect x="{yy * 30}" y="{mm * 30}" width="27" height="27" fill="{"#6FCF9F" if v >= 0 else "#E0AE5A"}" fill-opacity="{al:.2f}" data-m="{MON[mm]} {yy + 2008}" data-v="{pc(v)}" data-s="{pc(mB[m])}"/>')
    yl = "".join(f'<text x="{(y - 2008) * 30 + 13.5}" y="378" text-anchor="middle">{y}</text>' for y in yrs if y % 3 == 2)
    F["mosaic"] = f'<svg viewBox="0 0 {len(yrs) * 30 - 3} 384" role="img" aria-label="Monthly returns of v5c since 2008, one square per month">{"".join(cells)}{yl}</svg>'
    F["mread"] = f"{len(ms)} months of v5c, one square each. Green gained, amber lost, brighter is larger."
    # rolling 12-month excess and beta
    rd, rx, ry = [], [], []
    for i in range(11, len(ms)):
        w = ms[i - 11:i + 1]; rd.append(ms[i]); rx.append(round(tot([mA[m] for m in w]) * 100, 1)); ry.append(round(tot([mB[m] for m in w]) * 100, 1))
    beat = sum(x > y for x, y in zip(rx, ry)) / len(rx)
    F["rolltext"] = f"v5c was ahead of the S&amp;P 500 in {beat * 100:.0f}% of the {len(rx)} rolling 12-month periods. The longest stretches behind are where a holder would have been tempted to give up."
    runs = cur = 0
    for x, y in zip(rx, ry): cur = cur + 1 if x < y else 0; runs = max(runs, cur)
    F["rollrun"] = f"Longest run of 12-month periods behind the index: {runs} in a row."
    # crises
    def win(s, e): i = [j for j, d in enumerate(D) if s <= d <= e]; return tot([A[j] for j in i]), tot([B[j] for j in i])
    cr = [(n, s, e, *win(s, e)) for n, s, e in CRISES]
    F["crises"] = "".join(f'<tr><td>{n}</td><td class="per">{day(s)} to {day(e)}</td><td class="k">{pc(x)}</td><td>{pc(y)}</td><td>{"+" if x > y else "−"}{abs(x - y) * 100:.1f}</td></tr>' for n, s, e, x, y in cr)
    F["crisistext"] = f"v5c lost less than the index in {sum(x > y for *_, x, y in cr)} of these {len(cr)} sell-offs."
    # combination with Gotobi
    G = {}
    for r in csv.DictReader(open(ROOT / "outputs/gotobi-standard-1.3/gotobi-trades.csv")): G[r["date"]] = float(r["netPips"]) * .01 / float(r["entry"])
    ge = max(G); w = [i for i, d in enumerate(D) if "2019-01-01" <= d <= ge]; days = [D[i] for i in w]; g = [0.0] * len(w)
    for d, v in G.items():
        j = next((n for n, x in enumerate(days) if x >= d), None)
        if j is not None: g[j] += v
    x = [A[i] for i in w]; c = [p + 10 * q for p, q in zip(x, g)]; y = [B[i] for i in w]
    mx, mg = months(days, x), months(days, g); K = sorted(mx); cor = cov([mx[m] for m in K], [mg[m] for m in K]) / sd(list(mx.values())) / sd([mg[m] for m in K])
    F["corr"] = num(cor); cw = [C[i] for i in w]; sx, sc, sy, sg = stats(x, cw), stats(c, cw), stats(y, cw), stats([10 * v for v in g])
    F["combo"] = "".join(f'<tr><td>{t}</td>' + "".join(f'<td{" class=k" if n == 2 else ""}>{f(s[q])}</td>' for n, s in enumerate((sx, sg, sc, sy))) + "</tr>" for t, q, f in
                         [("Annual return", "ann", pc), ("Volatility", "vol", pc), ("Sharpe ratio", "sharpe", num), ("Maximum drawdown", "mdd", pc)])
    F["comboper"] = f"January 2019 to {day(ge)}"
    F["data"] = '<script type="application/json" id="fsd">' + json.dumps({"od": [D[k - 1]] + D[k:], "oa": ia, "ob": ib, "rd": rd, "rx": rx, "ry": ry}, separators=(",", ":")) + "</script>"
    return F


def main():
    F = build()
    for f in ("quant/factsheet.html", "index.html"):
        p = ROOT / f; s = o = p.read_text(encoding="utf-8")
        for key, v in F.items(): s = re.sub(rf"<!--fs:{key}-->.*?<!--/fs-->", lambda m: f"<!--fs:{key}-->{v}<!--/fs-->", s, flags=re.S)
        if s != o: p.write_text(s, encoding="utf-8")
    print("factsheet to", F["asof"])


if __name__ == "__main__":
    main()
