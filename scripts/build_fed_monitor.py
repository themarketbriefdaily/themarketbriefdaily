"""Builds data/fed-monitor.json for /fed-monitor.html.

Pulls US macro and Fed series from FRED (St. Louis Fed), applies the rule-of-thumb
thresholds, and scores each indicator by which way it pushes the Fed: tighten, ease or neutral.
Judgement inputs (margin debt, leading sector, earnings, accounting trust) come from
data/fed-monitor-inputs.json, edited by hand.

Uses the FRED API if FRED_API_KEY is set (recommended, free), otherwise the public
fredgraph CSV with polite spacing. Standard library only.
"""
import csv, datetime as dt, io, json, os, sys, time, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = DATA / "fed-monitor.json"
INPUTS = DATA / "fed-monitor-inputs.json"
KEY = os.environ.get("FRED_API_KEY", "").strip()
START = (dt.date.today() - dt.timedelta(days=365 * 3)).isoformat()
UA = {"User-Agent": "Mozilla/5.0 (themarketbriefdaily.com fed monitor)"}

SERIES = {
    "fedfunds": "DFEDTARU", "balance": "WALCL", "unrate": "UNRATE", "claims": "ICSA",
    "payems": "PAYEMS", "cpi": "CPIAUCSL", "core_cpi": "CPILFESL", "ppi": "PPIFIS",
    "core_pce": "PCEPILFE", "vix": "VIXCLS", "hy": "BAMLH0A0HYM2", "dgs10": "DGS10",
    "dgs2": "DGS2", "philly": "GACDFSA066MSFRBPHI", "chi_nonmfg": "CFSBCACTIVITYNMFG",
    "cfnai": "CFNAI", "umich": "UMCSENT",
}


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=15) as r:
        return r.read().decode("utf-8", "replace")


CSV_DIR = os.environ.get("FRED_CSV_DIR", "").strip()


def fetch(sid):
    if CSV_DIR:  # offline build from CSVs saved earlier (e.g. downloaded in a browser)
        f = Path(CSV_DIR) / f"{sid}.csv"
        if f.exists():
            out = []
            for row in list(csv.reader(io.StringIO(f.read_text())))[1:]:
                try:
                    out.append((row[0], float(row[1])))
                except (ValueError, IndexError):
                    pass
            return out
    for attempt in range(2 if not KEY else 4):
        try:
            if KEY:
                q = urllib.parse.urlencode({"series_id": sid, "api_key": KEY, "file_type": "json",
                                            "observation_start": START})
                obs = json.loads(get("https://api.stlouisfed.org/fred/series/observations?" + q))["observations"]
                rows = [(o["date"], o["value"]) for o in obs]
            else:
                txt = get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd={START}")
                if not txt.startswith("observation_date") and not txt.startswith("DATE"):
                    raise RuntimeError("blocked or not CSV")
                rows = [(r[0], r[1]) for r in csv.reader(io.StringIO(txt))][1:]
            out = []
            for d, v in rows:
                try:
                    out.append((d, float(v)))
                except ValueError:
                    pass
            if out:
                return out
            raise RuntimeError("empty")
        except Exception as e:  # noqa: BLE001
            wait = 4 * (attempt + 1) ** 2
            print(f"  {sid}: {e} (retry in {wait}s)")
            time.sleep(wait)
        finally:
            if not KEY:
                time.sleep(2.5)
    return []


BLS = {"unrate": "LNS14000000", "payems": "CES0000000001", "cpi": "CUSR0000SA0", "core_cpi": "CUSR0000SA0L1E", "ppi": "WPSFD4"}


def backups():
    """The same figures from the agencies that publish them, for when FRED ignores this server (it blocks many cloud hosts)."""
    out, y = {}, dt.date.today().year
    try:  # Bureau of Labor Statistics, public API, no key
        body = json.dumps({"seriesid": list(BLS.values()), "startyear": str(y - 3), "endyear": str(y)}).encode()
        req = urllib.request.Request("https://api.bls.gov/publicAPI/v1/timeseries/data/", data=body, headers={**UA, "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as r:
            got = json.loads(r.read())
        names = {v: k for k, v in BLS.items()}
        for s in got.get("Results", {}).get("series", []):
            rows = []
            for o in s["data"]:
                try:
                    if o["period"][1:] != "13":
                        rows.append((f"{o['year']}-{o['period'][1:]}-01", float(o["value"].replace(",", ""))))
                except ValueError:
                    pass
            if rows:
                out[names[s["seriesID"]]] = sorted(rows)
    except Exception as e:  # noqa: BLE001
        print("  BLS:", e)
    rates = {"dgs10": [], "dgs2": []}
    for year in (y - 1, y):  # US Treasury, daily par yields
        try:
            url = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/"
                   f"{year}/all?type=daily_treasury_yield_curve&field_tdr_date_value={year}&page&_format=csv")
            for row in csv.DictReader(io.StringIO(get(url))):
                d = dt.datetime.strptime(row["Date"], "%m/%d/%Y").date().isoformat()
                for k, c in (("dgs10", "10 Yr"), ("dgs2", "2 Yr")):
                    if row.get(c):
                        rates[k].append((d, float(row[c])))
        except Exception as e:  # noqa: BLE001
            print(f"  Treasury {year}:", e)
    out.update({k: sorted(v) for k, v in rates.items() if v})
    try:  # VIX close
        from fetch_data import yahoo_chart
        h = yahoo_chart("^VIX", "5y", "1d")
        out["vix"] = [(d, h["closes"][d]) for d in h["dates"]]
    except Exception as e:  # noqa: BLE001
        print("  VIX:", e)
    return {k: v for k, v in out.items() if v}


def at_or_before(s, d):
    v = [x for x in s if x[0] <= d]
    return v[-1] if v else None


def shift(date_str, days=0, months=0):
    d = dt.date.fromisoformat(date_str)
    if months:
        y, m = divmod(d.month - 1 - months, 12)
        d = d.replace(year=d.year + y, month=m + 1, day=1)
    return (d - dt.timedelta(days=days)).isoformat()


def yoy(s):
    """[(date, % change vs 12 months earlier)] for a monthly series."""
    idx = {d[:7]: v for d, v in s}
    out = []
    for d, v in s:
        p = idx.get(shift(d, months=12)[:7])
        if p:
            out.append((d, round((v / p - 1) * 100, 2)))
    return out


def mom(s, pct=True):
    out = []
    for (d0, v0), (d1, v1) in zip(s, s[1:]):
        out.append((d1, round((v1 / v0 - 1) * 100, 2) if pct else round(v1 - v0, 1)))
    return out


def rolling(s, n):
    return [(s[i][0], round(sum(v for _, v in s[i - n + 1:i + 1]) / n, 1)) for i in range(n - 1, len(s))]


def monthly(s):
    """Last observation of each month (for sparklines of daily/weekly series)."""
    m = {}
    for d, v in s:
        m[d[:7]] = (d, v)
    return list(m.values())


def nice(d):
    return (lambda x: f"{x.day} {x:%b %Y}")(dt.date.fromisoformat(d)) if d else ""


def band(v, lo, hi, below, mid, above):
    return below if v < lo else (above if v > hi else mid)


def indicator(key, name, group, s, unit, rule, sig, decimals=1, spark=None, note=""):
    if not s:
        return {"key": key, "name": name, "group": group, "missing": True, "rule": rule, "note": note}
    d, v = s[-1]
    prev = s[-2][1] if len(s) > 1 else None
    signal, reading = sig(round(v, decimals))
    sp = (spark or s)[-24:]
    return {"key": key, "name": name, "group": group, "date": d, "dp": decimals, "value": round(v, decimals),
            "prev": None if prev is None else round(prev, decimals), "unit": unit, "rule": rule,
            "reading": reading, "signal": signal, "note": note,
            "spark": [[a, round(b, 3)] for a, b in sp]}


def main():
    print("Fetching FRED series" + (" via API" if KEY else " via public CSV (set FRED_API_KEY for reliability)"))
    raw = {}
    for n, (k, sid) in enumerate(SERIES.items()):
        raw[k] = fetch(sid)
        if n == 1 and not raw["fedfunds"] and not raw["balance"]:
            print("FRED is not answering from this connection; using the agencies' own data where possible.")
            break
        print(f"  {k:11} {sid:20} {len(raw[k])} obs" + (f", latest {raw[k][-1]}" if raw[k] else " FAILED"))

    old = json.loads(OUT.read_text()) if OUT.exists() else {}
    if not raw["fedfunds"]:
        raw = {k: raw.get(k) or [] for k in SERIES}
        got = backups()
        for k, v in got.items():
            raw[k] = raw[k] or v
            print(f"  {k:11} backup source {len(v)} obs, latest {v[-1]}")
        if not got or not old:
            print("No backup source answered; keeping the previous Fed monitor data.")
            sys.exit(1)

    inputs = json.loads(INPUTS.read_text()) if INPUTS.exists() else {}
    T, E, N = "tighten", "ease", "neutral"

    # ---- Fed liquidity quadrant ----
    ff = raw["fedfunds"]
    rate_dir, last_move = None, None
    if ff:
        for (d0, v0), (d1, v1) in zip(ff, ff[1:]):
            if v1 != v0:
                last_move = {"date": d1, "from": v0, "to": v1, "dir": "hike" if v1 > v0 else "cut"}
        rate_dir = "rising" if last_move and last_move["dir"] == "hike" else "falling"
    bs = raw["balance"]
    bs_dir, bs_chg = None, None
    if bs:
        for weeks in (13, 26):
            then = at_or_before(bs, shift(bs[-1][0], days=7 * weeks))
            if then:
                bs_chg = round((bs[-1][1] / then[1] - 1) * 100, 2)
                if abs(bs_chg) >= 0.25 or weeks == 26:
                    bs_dir = "rising" if bs_chg > 0 else "falling"
                    bs_weeks = weeks
                    break
    quad = None
    if rate_dir and bs_dir:
        quad = {("falling", "rising"): "A", ("rising", "rising"): "B",
                ("falling", "falling"): "C", ("rising", "falling"): "D"}[(rate_dir, bs_dir)]

    # ---- indicators (thresholds from the video; substitutes adapted, see notes) ----
    claims4 = rolling(raw["claims"], 4)
    pay = mom(raw["payems"], pct=False)
    cpi_y, core_y, pce_y = yoy(raw["cpi"]), yoy(raw["core_cpi"]), yoy(raw["core_pce"])
    ppi_m = mom(raw["ppi"])
    infl = lambda v: band(v, 1.8, 2.2, (E, "Below the 2% target"), (N, "Near the 2% target"), (T, "Above the 2% target"))

    ind = [
        indicator("unrate", "Unemployment rate", "Jobs", raw["unrate"], "%",
                  "Under 4% strong · 4–5.5% okay · over 5.5% weak",
                  lambda v: band(v, 4.0, 5.5, (T, "Strong labour market"), (N, "Okay labour market"), (E, "Weak labour market"))),
        indicator("claims", "Initial jobless claims (4-week average)", "Jobs", [(d, v / 1000) for d, v in claims4], "k",
                  "Under 250k low · 250–350k normal · over 350k high",
                  lambda v: band(v, 250, 350, (T, "Few layoffs"), (N, "Normal layoffs"), (E, "Rising layoffs")), 0,
                  spark=monthly([(d, v / 1000) for d, v in claims4])),
        indicator("payems", "Non-farm payrolls (monthly change)", "Jobs", pay, "k",
                  "Under 50k weak · 50–250k normal · over 250k strong",
                  lambda v: band(v, 50, 250, (E, "Weak hiring"), (N, "Normal hiring"), (T, "Strong hiring")), 0),
        indicator("cpi", "CPI inflation (year on year)", "Inflation", cpi_y, "%", "Fed target 2% (±0.2pt)", infl, 1),
        indicator("core_cpi", "Core CPI (year on year)", "Inflation", core_y, "%", "Fed target 2% (±0.2pt)", infl, 1),
        indicator("ppi", "PPI final demand (month on month)", "Inflation", ppi_m, "%",
                  "0–0.2% okay · above hot · below 0 cooling",
                  lambda v: band(v, 0.0, 0.2, (E, "Producer prices falling"), (N, "Producer prices steady"), (T, "Producer prices rising fast")), 2),
        indicator("core_pce", "Core PCE (year on year), the Fed's preferred gauge", "Inflation", pce_y, "%",
                  "Fed target 2% (±0.2pt)", infl, 1),
        indicator("philly", "Manufacturing activity (Philadelphia Fed survey)", "Activity", raw["philly"], "",
                  "Free stand-in for ISM manufacturing. 0 = no change · over +10 strong (≈ PMI 55) · below 0 contracting",
                  lambda v: band(v, 0, 10, (E, "Contracting"), (N, "Expanding modestly"), (T, "Expanding strongly")), 1,
                  note="Substitute for the ISM manufacturing PMI, which is licensed. A diffusion index: 0 here is the PMI's 50."),
        indicator("chi_nonmfg", "Services activity (Chicago Fed survey, non-manufacturing)", "Activity", raw["chi_nonmfg"], "",
                  "Free stand-in for ISM services. 0 = trend · over +10 strong · below 0 contracting",
                  lambda v: band(v, 0, 10, (E, "Contracting"), (N, "Expanding modestly"), (T, "Expanding strongly")), 1,
                  note="Substitute for the ISM services PMI, which is licensed. A diffusion index centred on 0."),
        indicator("cfnai", "Chicago Fed National Activity Index", "Activity", raw["cfnai"], "",
                  "Free stand-in for the Chicago PMI. 0 = trend growth · over +0.2 above trend · below −0.7 recession risk",
                  lambda v: band(v, -0.7, 0.2, (E, "Recession-level weakness"), (N, "Around trend"), (T, "Above-trend growth")), 2,
                  note="Substitute for the Chicago PMI (MNI), which is licensed."),
        indicator("umich", "Consumer sentiment (University of Michigan)", "Activity", raw["umich"], "",
                  "Free stand-in for Conference Board confidence. Under 70 weak · 70–90 neutral · over 90 strong",
                  lambda v: band(v, 70, 90, (E, "Weak consumer mood"), (N, "Neutral consumer mood"), (T, "Strong consumer mood")), 1,
                  note="Substitute for the Conference Board index, which is licensed. Different scale (1966 = 100, long-run average about 85), so the video's 100–120 band is rescaled."),
    ]
    was = {i["key"]: i for i in old.get("indicators", []) if not i.get("missing")}
    kept = [i["key"] for i in ind if i.get("missing") and i["key"] in was]
    ind = [was[i["key"]] if i["key"] in kept else i for i in ind]
    t = sum(1 for i in ind if i.get("signal") == T)
    e = sum(1 for i in ind if i.get("signal") == E)
    lean = "tightening" if t - e >= 2 else ("easing" if e - t >= 2 else "balanced")

    # ---- market and credit ----
    vix = raw["vix"][-1] if raw["vix"] else None
    hy = raw["hy"][-1] if raw["hy"] else None
    d10 = raw["dgs10"][-1] if raw["dgs10"] else None
    d2 = raw["dgs2"][-1] if raw["dgs2"] else None
    markets = {
        "vix": vix and {"date": vix[0], "value": round(vix[1], 2), "spark": [[a, round(b, 2)] for a, b in monthly(raw["vix"])[-24:]]},
        "hy": hy and {"date": hy[0], "value": round(hy[1], 2), "spark": [[a, round(b, 2)] for a, b in monthly(raw["hy"])[-24:]]},
        "dgs10": d10 and {"date": d10[0], "value": d10[1]},
        "dgs2": d2 and {"date": d2[0], "value": d2[1]},
    }

    for k, v in markets.items():
        if not v and old.get("markets", {}).get(k):
            markets[k] = old["markets"][k]; kept.append(k)

    # ---- five boxes and traps ----
    md = inputs.get("marginDebt", {})
    margin_fall = None
    if md.get("latestBn") is not None and md.get("previousBn") is not None:
        margin_fall = md["latestBn"] < md["previousBn"]
    hiked_recently = bool(last_move and last_move["dir"] == "hike" and ff and
                          last_move["date"] >= shift(ff[-1][0], days=90))
    ls, eb, acc = inputs.get("leadingSector", {}), inputs.get("earningsBeats", {}), inputs.get("accountingTrust", {})
    boxes = [
        {"name": "Fear is high: VIX above 30", "ok": None if not vix else vix[1] > 30,
         "detail": f"VIX {vix[1]:.1f} on {nice(vix[0])}" if vix else "No data"},
        {"name": "The Fed is not raising rates", "ok": None if not ff else not hiked_recently,
         "detail": (f"Last move: {last_move['dir']} to {last_move['to']:.2f}%, in effect from {nice(last_move['date'])}" if last_move else "No recent move")},
        {"name": "Margin debt is falling (deleveraging)", "ok": margin_fall,
         "detail": (f"FINRA: ${md.get('latestBn'):,.0f}bn in {md.get('latestMonth')} vs ${md.get('previousBn'):,.0f}bn in {md.get('previousMonth')}"
                    if margin_fall is not None else "FINRA publishes this monthly. I have not added the latest figures yet.")},
        {"name": "A clear leading sector", "ok": ls.get("leading"),
         "detail": (ls.get("name", "") + (" — " + ls["note"] if ls.get("note") else "")) or "Your judgement"},
        {"name": "The leaders are beating earnings estimates", "ok": eb.get("value"), "detail": eb.get("note") or "Your judgement"},
    ]
    cpi_now = cpi_y[-1][1] if cpi_y else None
    traps = [
        {"name": "Credit is not freezing (high-yield spread)", "ok": None if not hy else hy[1] < 8,
         "detail": (f"{hy[1]:.2f}% over Treasuries on {nice(hy[0])}. Normal up to 8–10%; a credit crunch shows 15–20%." if hy else "No data")},
        {"name": "Inflation low enough for the Fed to rescue markets (CPI under 2.5%)",
         "ok": None if cpi_now is None else cpi_now < 2.5,
         "detail": f"CPI {cpi_now:.1f}% year on year" if cpi_now is not None else "No data"},
        {"name": "Trust in company accounts", "ok": acc.get("ok"), "detail": acc.get("note") or "Your judgement"},
    ]

    out = {
        "asOf": dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes"),
        "source": "FRED, Federal Reserve Bank of St. Louis" + (" (API)" if KEY else ""),
        "quadrant": {"id": quad, "rate": rate_dir, "lastMove": last_move,
                     "fedFunds": ff[-1] if ff else None,
                     "balanceSheet": {"dir": bs_dir, "changePct": bs_chg,
                                      "weeks": locals().get("bs_weeks"), "latest": bs[-1] if bs else None}},
        "lean": {"verdict": lean, "tighten": t, "ease": e, "neutral": len(ind) - t - e},
        "indicators": ind, "markets": markets, "boxes": boxes, "traps": traps,
        "inputsUpdated": inputs.get("updated"),
    }
    if kept or not ff:  # anything FRED alone publishes stays at its last reading, and the page says so
        if not ff:
            out["quadrant"] = old["quadrant"]
            boxes[1] = old["boxes"][1]
        if not hy:
            traps[0] = old["traps"][0]
        out["kept"] = sorted(set(kept)) + ([] if ff else ["fedfunds", "balance"])
        out["keptFrom"] = old.get("keptFrom") if old.get("kept") else old.get("asOf")
        if not ff:
            out["source"] = "Bureau of Labor Statistics, US Treasury and Cboe, with earlier figures from FRED"
    missing = [i["key"] for i in ind if i.get("missing")]
    if len(missing) > 6:
        print("Too many series failed; keeping the previous file.", missing)
        sys.exit(1)
    OUT.write_text(json.dumps(out, indent=1))
    print(f"Wrote {OUT} - quadrant {quad}, Fed lean {lean} ({t} tighten / {e} ease)")


if __name__ == "__main__":
    main()
