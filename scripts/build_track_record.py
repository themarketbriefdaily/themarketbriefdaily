"""Builds data/track-record.json from data/track-record-calls.json: live price, return since entry,
and the S&P 500 (SPY) return over the same dates. Uses Yahoo Finance via fetch_data's helpers."""
import datetime as dt, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from fetch_data import yahoo_chart  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SHORT = {"NVDA": "Nvidia", "ESIS": "European consumer staples"}
CALLS, OUT = ROOT / "data" / "track-record-calls.json", ROOT / "data" / "track-record.json"


def close_on(h, day, after=False):
    ds = h["dates"]
    pick = [d for d in ds if (d >= day if after else d <= day)]
    if not pick:
        return None, None
    d = pick[0] if after else pick[-1]
    return d, h["closes"][d]


def main():
    calls = [c for c in json.loads(CALLS.read_text(encoding="utf-8"))["calls"] if c.get("show", True)]
    # Compare like with like: SPY for dollar shares, Vanguard's accumulating S&P 500 fund (VUAG) for sterling ones.
    bench = {"USD": yahoo_chart("SPY", "5y", "1d"), "GBP": yahoo_chart("VUAG.L", "5y", "1d")}
    bench["GBX"] = bench["GBP"]
    rows = []
    for c in calls:
        h = yahoo_chart(c["yahoo"], "5y", "1d")
        if not h["dates"]:
            print(f"  - {c['yahoo']}: no price data"); continue
        last_d, last = h["dates"][-1], h["closes"][h["dates"][-1]]
        exit_d, exit_px = (c.get("exitDate"), c.get("exitPrice")) if c.get("status") == "closed" and c.get("exitPrice") else (last_d, last)
        entry, ed = c.get("entryPrice"), c.get("entryDate")
        if entry and last:  # pence vs pounds: Yahoo and Trading 212 sometimes quote the same London line in different units
            r = last / entry
            if r > 30:
                last, exit_px = last / 100, exit_px / 100
                h = {"dates": h["dates"], "closes": {d: v / 100 for d, v in h["closes"].items()}}
            elif r < 1 / 30:
                last, exit_px = last * 100, exit_px * 100
                h = {"dates": h["dates"], "closes": {d: v * 100 for d, v in h["closes"].items()}}
        ret = (exit_px / entry - 1) if entry else None
        spy_ret, spy = None, bench.get(c.get("currency") or "USD", bench["USD"])
        lots = c.get("lots") or ([[ed, 1.0]] if ed else [])
        _, s1 = close_on(spy, exit_d)
        if lots and s1:  # the same money put into the index on the same buy dates
            parts = [(w, close_on(spy, d)[1]) for d, w in lots]
            if all(px for _, px in parts):
                spy_ret = sum(w * (s1 / px - 1) for w, px in parts) / sum(w for w, _ in parts)
        days = (dt.date.fromisoformat(exit_d) - dt.date.fromisoformat(ed)).days if ed else None
        spark = [[d, round(h["closes"][d], 4)] for d in h["dates"] if not ed or d >= ed][-120:]
        rows.append({"ticker": c["ticker"], "name": c["name"], "currency": c.get("currency", ""), "status": c.get("status", "open"),
                     "entryDate": ed, "entryPrice": entry, "price": round(exit_px, 4), "priceDate": exit_d,
                     "ret": None if ret is None else round(ret, 6), "spyRet": None if spy_ret is None else round(spy_ret, 6),
                     "excess": None if ret is None or spy_ret is None else round(ret - spy_ret, 6), "days": days,
                     "thesis": c.get("thesis", ""), "short": c.get("short") or SHORT.get(c["ticker"], ""), "url": c.get("url", ""), "kind": c.get("kind", "call"), "buys": len(lots), "spark": spark})
        print(f"  + {c['ticker']}: {ret if ret is None else f'{ret:+.1%}'} vs SPY {spy_ret if spy_ret is None else f'{spy_ret:+.1%}'}")
    calls_only = [r for r in rows if r["kind"] == "call"]
    done = [r for r in calls_only if r["ret"] is not None]
    summary = {"calls": len(calls_only), "winners": sum(r["ret"] > 0 for r in done),
               "beatSpy": sum(1 for r in done if r["excess"] is not None and r["excess"] > 0),
               "avgRet": round(sum(r["ret"] for r in done) / len(done), 4) if done else None,
               "avgExcess": round(sum(r["excess"] for r in done if r["excess"] is not None) / max(1, sum(r["excess"] is not None for r in done)), 4) if done else None}
    OUT.write_text(json.dumps({"asOf": dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes"), "summary": summary, "rows": rows}, indent=1), encoding="utf-8")
    print(f"Wrote {OUT.name}: {len(rows)} calls")


if __name__ == "__main__":
    main()
