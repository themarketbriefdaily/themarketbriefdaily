"""Company profits for the "What the price assumes" page, written to data/profits.json.

One row per company: the last four financial years and the latest twelve months of profit after tax, leaving out items
Yahoo classes as one-off, plus shares in issue. Amounts are in millions of the reporting currency. Standard library only.
Runs on Saturdays, or when the file is missing. A company that fails keeps its previous row.
"""
import datetime as dt, json, sys, time, urllib.parse
from pathlib import Path
from fetch_data import http_get

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "profits.json"
SYMS = ("AAPL MSFT NVDA GOOGL AMZN META TSLA AVGO LLY V MA UNH XOM CVX COST WMT PG JNJ HD KO PEP PM MO NFLX AMD INTC QCOM MU CRM ORCL ADBE "
        "PLTR UBER SHOP DIS NKE MCD SBUX BA CAT GE PFE MRK ABBV TMO ZM PYPL T VZ ARM ASML SHEL.L BP.L AZN.L GSK.L ULVR.L DGE.L BATS.L IMB.L "
        "RKT.L TSCO.L SBRY.L MKS.L NXT.L JD.L BRBY.L IAG.L EZJ.L CPG.L RR.L BA.L REL.L EXPN.L RIO.L AAL.L NG.L SSE.L CNA.L VOD.L BT-A.L "
        "SGE.L AUTO.L RMV.L LSEG.L HSBA.L BARC.L LLOY.L NWG.L").split()
TYPES = "annualNormalizedIncome,trailingNormalizedIncome,quarterlyOrdinarySharesNumber"


def fetch(sym):
    q = urllib.parse.urlencode({"type": TYPES, "period1": 1420070400, "period2": int(time.time())})
    res = json.loads(http_get(f"https://query1.finance.yahoo.com/ws/fundamentals-timeseries/v1/finance/timeseries/{urllib.parse.quote(sym)}?{q}"))
    got = {}
    for x in res["timeseries"]["result"]:
        k = x["meta"]["type"][0]
        got[k] = [(v["asOfDate"], v["reportedValue"]["raw"], v.get("currencyCode")) for v in x.get(k) or [] if v]
    y, t, s = (got[k] for k in TYPES.split(","))
    y, t, s = y[-4:], t[-1], s[-1]
    shares = s[1]
    px = ROOT / "data" / "px" / f"{sym}.json"  # a split after the last accounts changes the share count
    if px.exists():
        for day, ratio in json.loads(px.read_text()).get("sp", []):
            if day > (dt.date.fromisoformat(s[0]) - dt.date(1970, 1, 1)).days:
                shares *= ratio
    return row(sym, [round(v[1] / 1e6) for v in y], y[-1][0][:7], round(t[1] / 1e6), t[0][:7], round(shares / 1e6), t[2])


def row(sym, years, last, ttm, at, shares, cur):
    return {"s": sym, "y": years, "fy": last, "t": ttm, "at": at, "sh": shares, "c": cur}


def usable(r):
    """Leave out losses and years where profit collapsed for a one-off reason, because growth from there means nothing."""
    good = sorted(v for v in r["y"][-3:] if v > 0)
    return r["t"] > 0 and len(good) > 1 and r["t"] >= 0.35 * good[len(good) // 2]


def main():
    old = {r["s"]: r for r in json.loads(OUT.read_text())["rows"]} if OUT.exists() else {}
    if old and dt.datetime.now(dt.timezone.utc).weekday() != 5 and "--full" not in sys.argv:
        print("Profits are refreshed on Saturdays."); return
    rows, bad = [], []
    for sym in SYMS:
        try:
            r = fetch(sym)
        except Exception as e:  # noqa: BLE001
            bad.append(f"{sym}: {type(e).__name__}"); r = old.get(sym)
        if r and usable(r):
            rows.append(r)
        time.sleep(0.15)
    if len(bad) > len(SYMS) // 2:
        print("Most companies failed; keeping the previous file.", bad[:5]); return
    OUT.write_text(json.dumps({"at": dt.date.today().isoformat(), "rows": rows}, separators=(",", ":")))
    print(f"{len(rows)} companies written, {len(bad)} failed {bad[:8]}")


if __name__ == "__main__":
    main()
