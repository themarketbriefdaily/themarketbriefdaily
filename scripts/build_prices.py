"""Price history for the portfolio tracker, written to data/px/.

universe.json   every supported investment, with its type, sector and region
<SYMBOL>.json   daily closes since 2018 plus splits and dividends, rebuilt on Saturdays or when missing
latest.json     the last ten closes of everything, rebuilt on every run
Closes are adjusted for splits and not for dividends. Standard library only.
"""
import datetime as dt, json, sys, time, urllib.parse
from pathlib import Path
from fetch_data import http_get

OUT = Path(__file__).resolve().parents[1] / "data" / "px"
FX = ["GBPUSD=X", "GBPEUR=X"]
# symbol | name | type | sector or theme | region
U = """VWRP.L|Vanguard FTSE All-World (Acc)|Fund|Broad market|World
VWRL.L|Vanguard FTSE All-World (Dist)|Fund|Broad market|World
FWRG.L|Invesco FTSE All-World (Acc)|Fund|Broad market|World
VHVG.L|Vanguard Developed World (Acc)|Fund|Broad market|World
VEVE.L|Vanguard Developed World (Dist)|Fund|Broad market|World
SWDA.L|iShares MSCI World (Acc)|Fund|Broad market|World
IWDA.L|iShares MSCI World (Acc, USD)|Fund|Broad market|World
HMWO.L|HSBC MSCI World|Fund|Broad market|World
WLDS.L|iShares World Small Cap (GBP)|Fund|Broad market|World
WSML.L|iShares World Small Cap (USD)|Fund|Broad market|World
VHYL.L|Vanguard High Dividend (Dist)|Fund|Broad market|World
VHYG.L|Vanguard High Dividend (Acc)|Fund|Broad market|World
VUSA.L|Vanguard S&P 500 (Dist)|Fund|Broad market|United States
VUAG.L|Vanguard S&P 500 (Acc)|Fund|Broad market|United States
CSP1.L|iShares S&P 500 (Acc)|Fund|Broad market|United States
SPXL.L|SPDR S&P 500 (Acc)|Fund|Broad market|United States
SPY5.L|SPDR S&P 500 (Dist, USD)|Fund|Broad market|United States
SPY|SPDR S&P 500 (US listed)|Fund|Broad market|United States
QQQ|Invesco QQQ (US listed)|Fund|Technology|United States
EQQQ.L|Invesco Nasdaq-100|Fund|Technology|United States
EQGB.L|Invesco Nasdaq-100 (GBP hedged)|Fund|Technology|United States
CNDX.L|iShares Nasdaq-100 (Acc)|Fund|Technology|United States
IITU.L|iShares S&P 500 Technology|Fund|Technology|United States
3USL.L|WisdomTree S&P 500 3x Leveraged|Fund|Leveraged|United States
SEMI.L|iShares Global Semiconductors|Fund|Technology|World
SMGB.L|VanEck Semiconductors|Fund|Technology|World
ISF.L|iShares FTSE 100 (Dist)|Fund|Broad market|United Kingdom
VUKE.L|Vanguard FTSE 100 (Dist)|Fund|Broad market|United Kingdom
VUKG.L|Vanguard FTSE 100 (Acc)|Fund|Broad market|United Kingdom
VMID.L|Vanguard FTSE 250 (Dist)|Fund|Broad market|United Kingdom
IUKD.L|iShares UK Dividend|Fund|Broad market|United Kingdom
VERG.L|Vanguard Europe ex UK (Acc)|Fund|Broad market|Europe
ESIS.L|iShares Europe Consumer Staples|Fund|Consumer staples|Europe
VJPN.L|Vanguard Japan (Dist)|Fund|Broad market|Japan
VFEM.L|Vanguard Emerging Markets (Dist)|Fund|Broad market|Emerging markets
VFEG.L|Vanguard Emerging Markets (Acc)|Fund|Broad market|Emerging markets
EIMI.L|iShares Emerging Markets (Acc)|Fund|Broad market|Emerging markets
VGOV.L|Vanguard UK Gilts|Bonds|Government bonds|United Kingdom
IGLT.L|iShares UK Gilts|Bonds|Government bonds|United Kingdom
VAGS.L|Vanguard Global Bonds (GBP hedged)|Bonds|Global bonds|World
AGGG.L|iShares Global Bonds|Bonds|Global bonds|World
ERNS.L|iShares Ultrashort Bond|Cash funds|Money market|United Kingdom
CSH2.L|Amundi Smart Overnight Return|Cash funds|Money market|United Kingdom
SGLN.L|iShares Physical Gold (GBP)|Commodities|Gold|World
IGLN.L|iShares Physical Gold (USD)|Commodities|Gold|World
PHAU.L|WisdomTree Physical Gold|Commodities|Gold|World
SSLN.L|iShares Physical Silver|Commodities|Silver|World
PHAG.L|WisdomTree Physical Silver|Commodities|Silver|World
SMT.L|Scottish Mortgage Trust|Fund|Investment trust|World
FCIT.L|F&C Investment Trust|Fund|Investment trust|World
CTY.L|City of London Trust|Fund|Investment trust|United Kingdom
AAPL|Apple|Share|Technology|United States
MSFT|Microsoft|Share|Technology|United States
NVDA|Nvidia|Share|Technology|United States
GOOGL|Alphabet (A)|Share|Communication|United States
GOOG|Alphabet (C)|Share|Communication|United States
AMZN|Amazon|Share|Consumer|United States
META|Meta Platforms|Share|Communication|United States
TSLA|Tesla|Share|Consumer|United States
AVGO|Broadcom|Share|Technology|United States
BRK-B|Berkshire Hathaway (B)|Share|Financials|United States
LLY|Eli Lilly|Share|Healthcare|United States
JPM|JPMorgan Chase|Share|Financials|United States
V|Visa|Share|Financials|United States
MA|Mastercard|Share|Financials|United States
UNH|UnitedHealth|Share|Healthcare|United States
XOM|ExxonMobil|Share|Energy|United States
CVX|Chevron|Share|Energy|United States
COST|Costco|Share|Consumer staples|United States
WMT|Walmart|Share|Consumer staples|United States
PG|Procter & Gamble|Share|Consumer staples|United States
JNJ|Johnson & Johnson|Share|Healthcare|United States
HD|Home Depot|Share|Consumer|United States
KO|Coca-Cola|Share|Consumer staples|United States
PEP|PepsiCo|Share|Consumer staples|United States
PM|Philip Morris|Share|Consumer staples|United States
MO|Altria|Share|Consumer staples|United States
NFLX|Netflix|Share|Communication|United States
AMD|AMD|Share|Technology|United States
INTC|Intel|Share|Technology|United States
QCOM|Qualcomm|Share|Technology|United States
MU|Micron|Share|Technology|United States
CRM|Salesforce|Share|Technology|United States
ORCL|Oracle|Share|Technology|United States
ADBE|Adobe|Share|Technology|United States
PLTR|Palantir|Share|Technology|United States
UBER|Uber|Share|Industrials|United States
SHOP|Shopify|Share|Technology|Canada
DIS|Disney|Share|Communication|United States
NKE|Nike|Share|Consumer|United States
MCD|McDonald's|Share|Consumer|United States
SBUX|Starbucks|Share|Consumer|United States
BA|Boeing|Share|Industrials|United States
CAT|Caterpillar|Share|Industrials|United States
GE|GE Aerospace|Share|Industrials|United States
PFE|Pfizer|Share|Healthcare|United States
MRK|Merck|Share|Healthcare|United States
ABBV|AbbVie|Share|Healthcare|United States
TMO|Thermo Fisher|Share|Healthcare|United States
TMDX|TransMedics|Share|Healthcare|United States
ZM|Zoom|Share|Technology|United States
PYPL|PayPal|Share|Financials|United States
SOFI|SoFi|Share|Financials|United States
COIN|Coinbase|Share|Financials|United States
HOOD|Robinhood|Share|Financials|United States
T|AT&T|Share|Communication|United States
VZ|Verizon|Share|Communication|United States
ARM|Arm Holdings|Share|Technology|United Kingdom
TSM|TSMC|Share|Technology|Emerging markets
ASML|ASML|Share|Technology|Europe
BABA|Alibaba|Share|Consumer|Emerging markets
SHEL.L|Shell|Share|Energy|United Kingdom
BP.L|BP|Share|Energy|United Kingdom
AZN.L|AstraZeneca|Share|Healthcare|United Kingdom
GSK.L|GSK|Share|Healthcare|United Kingdom
HSBA.L|HSBC|Share|Financials|United Kingdom
BARC.L|Barclays|Share|Financials|United Kingdom
LLOY.L|Lloyds|Share|Financials|United Kingdom
NWG.L|NatWest|Share|Financials|United Kingdom
STAN.L|Standard Chartered|Share|Financials|United Kingdom
LSEG.L|London Stock Exchange Group|Share|Financials|United Kingdom
PRU.L|Prudential|Share|Financials|United Kingdom
LGEN.L|Legal & General|Share|Financials|United Kingdom
AV.L|Aviva|Share|Financials|United Kingdom
III.L|3i Group|Share|Financials|United Kingdom
ULVR.L|Unilever|Share|Consumer staples|United Kingdom
DGE.L|Diageo|Share|Consumer staples|United Kingdom
BATS.L|British American Tobacco|Share|Consumer staples|United Kingdom
IMB.L|Imperial Brands|Share|Consumer staples|United Kingdom
RKT.L|Reckitt|Share|Consumer staples|United Kingdom
TSCO.L|Tesco|Share|Consumer staples|United Kingdom
SBRY.L|Sainsbury's|Share|Consumer staples|United Kingdom
MKS.L|Marks & Spencer|Share|Consumer|United Kingdom
NXT.L|Next|Share|Consumer|United Kingdom
JD.L|JD Sports|Share|Consumer|United Kingdom
BRBY.L|Burberry|Share|Consumer|United Kingdom
IAG.L|British Airways owner IAG|Share|Industrials|United Kingdom
EZJ.L|easyJet|Share|Industrials|United Kingdom
CPG.L|Compass Group|Share|Consumer|United Kingdom
RR.L|Rolls-Royce|Share|Industrials|United Kingdom
BA.L|BAE Systems|Share|Industrials|United Kingdom
REL.L|RELX|Share|Industrials|United Kingdom
EXPN.L|Experian|Share|Industrials|United Kingdom
RIO.L|Rio Tinto|Share|Materials|United Kingdom
AAL.L|Anglo American|Share|Materials|United Kingdom
GLEN.L|Glencore|Share|Materials|United Kingdom
NG.L|National Grid|Share|Utilities|United Kingdom
SSE.L|SSE|Share|Utilities|United Kingdom
CNA.L|Centrica|Share|Utilities|United Kingdom
VOD.L|Vodafone|Share|Communication|United Kingdom
BT-A.L|BT Group|Share|Communication|United Kingdom
SGE.L|Sage|Share|Technology|United Kingdom
AUTO.L|Auto Trader|Share|Communication|United Kingdom
RMV.L|Rightmove|Share|Communication|United Kingdom
BTC-GBP|Bitcoin|Crypto|Crypto|World
ETH-GBP|Ethereum|Crypto|Crypto|World"""
ROWS = [r.split("|") for r in U.splitlines()]
FUNDS = {r[0] for r in ROWS if r[2] in ("Fund", "Bonds", "Cash funds") and r[3] != "Leveraged"}


def fname(sym):
    return sym.replace("=X", "")


def sig(v, n=6):
    return float(f"{v:.{n}g}")


def chart(sym, **q):
    q.update(interval="1d", events="div,split")
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?" + urllib.parse.urlencode(q)
    try:
        return json.loads(http_get(url))["chart"]["result"][0]
    except (ValueError, KeyError, TypeError, IndexError):
        return None


def rows(c):
    """[(day number, close)] in local exchange days, using the quote when the newest close is still blank."""
    m, off, got = c["meta"], c["meta"].get("gmtoffset", 0), {}
    for t, v in zip(c.get("timestamp") or [], c["indicators"]["quote"][0].get("close") or []):
        if v and v > 0:
            got[(t + off) // 86400] = float(v)
    px, pt = m.get("regularMarketPrice"), m.get("regularMarketTime")
    if px and pt and (not got or (pt + off) // 86400 >= max(got)):
        got[(pt + off) // 86400] = float(px)
    return clean(sorted(got.items()), m.get("symbol", ""))


def clean(r, sym):
    """Yahoo sometimes puts a London fund's dollar price (or a price 100 times too small) in with its pound prices.
    Remove single days like that, and start the history after any older stretch in the wrong unit."""
    if not sym.endswith(".L"):
        return r
    cut = max((i for i in range(1, len(r)) if not 0.05 < r[i][1] / r[i - 1][1] < 20 and all(abs(r[j][1] / r[i][1] - 1) < .3 for j in range(i, min(i + 5, len(r))))), default=0)
    r = r[cut:]
    if sym in FUNDS:  # a broad fund does not move this far in a day and stay there, so the price before it was in dollars
        r = r[max((i for i in range(1, len(r) - 1) if not 0.84 < r[i][1] / r[i - 1][1] < 1.19 and 0.94 < r[i + 1][1] / r[i][1] < 1.06), default=0):]
    out = r[:1]
    for i in range(1, len(r)):
        k = r[i][1] / out[-1][1]
        odd = k > 1.12 or k < 0.88
        low = 1.12 if sym in FUNDS else 1.15
        if odd and i + 1 < len(r) and abs(r[i + 1][1] / out[-1][1] - 1) < 0.05 and (low < k < 1.5 or 0.66 < k < 0.87 or k > 20 or k < 0.05):
            continue
        # newest price: nothing after it to compare with, so hold back a jump that a broad fund would not make
        if i + 1 == len(r) and sym in FUNDS and not 0.82 < k < 1.18:
            continue
        out.append(r[i])
    return out


def money(c):
    """Currency and the divisor that turns pence into pounds."""
    cur = c["meta"].get("currency", "USD")
    return ("GBP", 100) if cur in ("GBp", "GBX") else (cur, 1)


def pack(sym, c):
    r = rows(c); cur, div = money(c); off = c["meta"].get("gmtoffset", 0); e = c.get("events") or {}
    return {"s": sym, "c": cur, "d0": r[0][0], "d": [b[0] - a[0] for a, b in zip(r, r[1:])], "p": [sig(v / div) for _, v in r],
            "sp": sorted([(x["date"] + off) // 86400, x["numerator"] / x["denominator"]] for x in (e.get("splits") or {}).values() if x.get("denominator")),
            "dv": sorted([(x["date"] + off) // 86400, sig(x["amount"] / div)] for x in (e.get("dividends") or {}).values())}


def dump(path, obj):
    path.write_text(json.dumps(obj, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    full = "--full" in sys.argv or dt.datetime.now(dt.timezone.utc).weekday() == 5
    dump(OUT / "universe.json", [{"s": s, "n": n, "t": t, "k": k, "r": r} for s, n, t, k, r in ROWS])
    old = json.loads((OUT / "latest.json").read_text()) if (OUT / "latest.json").exists() else {"q": {}}
    q, ok, bad = dict(old.get("q", {})), 0, []
    for sym in FX + [r[0] for r in ROWS]:
        f = OUT / (fname(sym) + ".json")
        prev = json.loads(f.read_text()) if f.exists() else None
        need = full or prev is None or prev.get("weekly")
        c = chart(sym, period1=1514764800, period2=int(time.time())) if need else chart(sym, range="1mo")
        if not c or not rows(c):
            bad.append(sym); continue
        if need:
            dump(f, pack(sym, c))
        cur, div = money(c)
        q[fname(sym)] = {"c": cur, "r": [[d, sig(v / div)] for d, v in rows(c)[-10:]]}
        # a split since the last rebuild changes every earlier price, so rebuild that one now
        if not need and (c.get("events") or {}).get("splits"):
            full_c = chart(sym, period1=1514764800, period2=int(time.time()))
            if full_c:
                dump(f, pack(sym, full_c))
        ok += 1; time.sleep(0.15)
    if ok < len(ROWS) // 2:
        print("Most prices failed; keeping the previous file.", bad[:10]); return
    dump(OUT / "latest.json", {"at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes"), "q": q})
    print(f"{ok} prices updated, {len(bad)} failed {bad[:10]}")


if __name__ == "__main__":
    main()
