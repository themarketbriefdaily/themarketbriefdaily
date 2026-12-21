"""Export your open Trading 212 positions as public research calls. Run on your own PC only.

Read-only: it calls two GET endpoints (positions and order history) with the key Money Hub already uses
(Desktop\\Trading212\\.quant_env, or TRADING212_API_KEY/SECRET in Money Hub's .env.local).
It never prints or saves the key. It writes data/track-record-calls.json with ticker, name, first buy date
and average entry price only: no quantities, values or account totals.
Edit that file to hide a position (set "show": false) or add a thesis; your edits are kept on the next run.
"""
import base64, datetime as dt, json, os, sys, time, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "track-record-calls.json"
HOME = Path(os.path.expanduser("~"))
# Money Hub's key is the Stocks ISA key: the ISA holds the research calls. The .quant_env key belongs to the
# separate v5c strategy account and is only a fallback.
KEY_FILES = [HOME / "Downloads" / "money-hub-broke" / "broke" / ".env.local",
             HOME / "OneDrive" / "Desktop" / "Trading212" / ".quant_env", HOME / "Desktop" / "Trading212" / ".quant_env"]
SUFFIX = {"l": ".L", "d": ".DE", "p": ".PA", "a": ".AS", "m": ".MI", "e": ".MC"}


def read_key():
    for f in KEY_FILES:
        if not f.exists():
            continue
        vals = {}
        for line in f.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = line.strip()
            if not line or line.lower().startswith(("rem", "#")) or "=" not in line:
                continue
            k, v = line.split("=", 1)
            vals[k.strip()] = v.strip().strip("'\"")
        key = vals.get("TRADING212_API_KEY") or vals.get("T212_API_KEY")
        sec = vals.get("TRADING212_API_SECRET") or vals.get("T212_API_SECRET")
        env = vals.get("TRADING212_ENV", "live")
        if key and sec and not key.lower().startswith("your_"):
            return key, sec, env, f.name
    sys.exit("No Trading 212 key found in .quant_env or Money Hub's .env.local.")


def get(path, auth, env):
    url = f"https://{'demo' if env == 'demo' else 'live'}.trading212.com/api/v0{path}"
    for attempt in range(4):
        req = urllib.request.Request(url, headers={"Authorization": auth, "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            if e.code == 429:
                print("  rate limited, waiting 15s ..."); time.sleep(15); continue
            raise RuntimeError(f"HTTP {e.code} on {path.split('?')[0]}")
    raise RuntimeError("Trading 212 kept rate limiting")


def find(d, *names):
    """First value whose key matches one of names, searching nested dicts."""
    if not isinstance(d, dict):
        return None
    for n in names:
        if n in d and d[n] not in (None, ""):
            return d[n]
    for v in d.values():
        if isinstance(v, dict):
            r = find(v, *names)
            if r not in (None, ""):
                return r
    return None


def yahoo_symbol(t212):
    base = t212.replace("_EQ", "")
    if base.endswith("_US"):
        return base[:-3]
    head = base.rstrip("abcdefghijklmnopqrstuvwxyz")
    tail = base[len(head):]
    return head + SUFFIX.get(tail[:1], "") if tail else head


def main():
    key, sec, env, src = read_key()
    acct = "isa" if src == ".env.local" else "strategy"
    auth = "Basic " + base64.b64encode(f"{key}:{sec}".encode()).decode()
    print(f"Using the Trading 212 key in {src} ({env} account). Read-only requests only.")
    positions = get("/equity/positions", auth, env)
    print(f"  {len(positions)} open positions")
    first_buy = {}
    try:
        path, pages = "/equity/history/orders?limit=50", 0
        while path and pages < 40:
            js = get(path, auth, env); pages += 1
            for it in js.get("items", []):
                tk = find(it, "ticker")
                side = str(find(it, "side", "type") or "").upper()
                qty = find(it, "filledQuantity", "quantity")
                status = str(find(it, "status") or "FILLED").upper()
                when = find(it, "filledAt", "dateExecuted", "dateModified", "dateCreated", "createdAt")
                if not tk or not when or "SELL" in side or status not in ("FILLED", "PARTIALLY_FILLED", "EXECUTED"):
                    continue
                try:
                    if float(qty) <= 0:
                        continue
                except (TypeError, ValueError):
                    pass
                d = str(when)[:10]
                first_buy[tk] = min(first_buy.get(tk, d), d)
            nxt = js.get("nextPagePath")
            path = nxt.replace("/api/v0", "") if nxt else None
            if path:
                time.sleep(10.5)  # order history allows about 6 requests a minute
        print(f"  order history read: {pages} page(s)")
    except RuntimeError as e:
        print(f"  could not read order history ({e}); buy dates will come from the positions where available")

    old = {c["t212"]: c for c in json.loads(OUT.read_text(encoding="utf-8")).get("calls", [])} if OUT.exists() else {}
    calls = []
    for p in positions:
        tk = find(p, "ticker")
        if not tk:
            continue
        name = find(p, "name") or tk
        avg = find(p, "averagePricePaid", "averagePrice", "avgPrice")
        cur = find(p, "currencyCode", "currency") or ""
        date = first_buy.get(tk) or str(find(p, "createdAt", "initialFillDate", "openDate") or "")[:10] or None
        prev = old.get(tk, {})
        c = {"t212": tk, "ticker": prev.get("ticker") or yahoo_symbol(tk).split(".")[0], "yahoo": prev.get("yahoo") or yahoo_symbol(tk),
             "name": prev.get("name") or name, "currency": prev.get("currency") or cur,
             "entryDate": prev.get("entryDate") if prev.get("lockDate") else date,
             "entryPrice": round(float(avg), 4) if avg is not None else prev.get("entryPrice"),
             "thesis": prev.get("thesis", ""), "show": prev.get("show", True), "status": "open", "account": acct}
        if prev.get("lockDate"):
            c["lockDate"] = True
        calls.append(c)
    for tk, prev in old.items():  # positions you have since sold stay on the record as closed
        if tk not in {c["t212"] for c in calls} and prev.get("account", acct) == acct:
            prev["status"] = "closed"; calls.append(prev)
    calls.sort(key=lambda c: (c.get("entryDate") or "9999"), reverse=True)
    OUT.write_text(json.dumps({"updated": dt.date.today().isoformat(), "calls": calls}, indent=1), encoding="utf-8")
    print("\n  Ticker     First buy    Avg entry")
    for c in calls:
        print(f"  {c['ticker']:<10} {str(c.get('entryDate') or '?'):<12} {c.get('entryPrice')} {c.get('currency','')}{'' if c.get('show', True) else '  (hidden)'}")
    print(f"\nSaved {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
