"""One definition of the site's menu, footer, 'next in research' links, sitemap and search index.
Edit NAV / FOOT / SEQ below, run `python scripts/build_site_nav.py`, and every page is updated."""
import html, json, re, subprocess
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP = ("_build", "outputs", "logs", "docs", "dataold", "hub-strategies", "assets", "scripts", "config", "node_modules")
V = "7"
NAV = [
    ("Research", "/research.html", [
        ("/research.html#strategies", "Strategies", "v5c, Gotobi and the equity-bond study"),
        ("/research.html#company", "Company research", "Harbour buyout, Unilever, Shell"),
        ("/posts.html", "The brief", "Notes on macro, markets and testing"),
        ("/methodology.html", "How we test", "What each result has to pass")]),
    ("Live data", "/fed-monitor.html", [
        ("/fed-monitor.html", "Fed monitor", "Which way US data pushes the Fed"),
        ("/quant/factsheet.html", "v5c factsheet", "Monthly returns, updated each weekday"),
        ("/track-record.html", "Track record", "Dated positions against the S&P 500")]),
    ("Learn", "/education.html", [
        ("/start.html", "Start investing", "The basics in plain English"),
        ("/education.html#modules", "Courses", "Six master's-level modules"),
        ("/education.html#foundations", "Primers", "Markets, asset classes, investing"),
        ("/education.html#tools", "Calculators", "DCF and bond yield"),
        ("/glossary.html", "Glossary", "237 terms in plain English")]),
    ("About", "/about.html", [
        ("/about.html", "Karlo Weeks", "Background, experience and skills"),
        ("/contact.html", "Contact", "Questions, errors and roles")]),
]
FOOT = [
    ("Research", [("/research.html", "All research"), ("/research.html#strategies", "Strategies"), ("/research.html#company", "Company research"), ("/posts.html", "The brief"), ("/methodology.html", "How we test")]),
    ("Live data", [("/fed-monitor.html", "Fed monitor"), ("/quant/factsheet.html", "v5c factsheet"), ("/track-record.html", "Track record")]),
    ("Learn", [("/start.html", "Start investing"), ("/education.html", "Courses and primers"), ("/tools/dcf.html", "DCF calculator"), ("/tools/bond-yield.html", "Bond yield calculator"), ("/glossary.html", "Glossary")]),
    ("About", [("/about.html", "Karlo Weeks"), ("/contact.html", "Contact"), ("/disclaimer.html", "Disclaimer"), ("/disclaimer.html#privacy", "Privacy")]),
]
SEQ = [("quant/v5c.html", "v5c regime allocation"), ("quant/gotobi.html", "Gotobi USD/JPY"),
       ("project-regimes.html", "When do Treasuries stop hedging equities?"), ("project-harbour.html", "Project Harbour"),
       ("project-unilever.html", "Unilever: what the share price needs"), ("project-shell.html", "Shell: the oil price in the share price")]


def section(f):
    if f.startswith(("courses/", "tools/", "education", "glossary", "start")): return "Learn"
    if f in ("fed-monitor.html", "track-record.html", "quant/factsheet.html"): return "Live data"
    if f in ("about.html", "contact.html", "disclaimer.html"): return "About"
    if f.startswith(("quant/", "project-", "posts")) or f in ("research.html", "methodology.html"): return "Research"
    return None


def header(f):
    sec, here, out = section(f), "/" + f, []
    for name, href, kids in NAV:
        cur = ' aria-current="true"' if name == sec else ""
        dd = "".join(f'<a href="{h}"' + (' aria-current="page"' if h == here else "") + f'><b>{html.escape(t)}</b><span>{html.escape(d)}</span></a>' for h, t, d in kids)
        out.append(f'<div class="mi"><a class="top" href="{href}"{cur}>{name}</a><div class="dd">{dd}</div></div>')
    return ('<header class="hdr"><div class="wrap">\n <a class="brand" href="/"><i aria-hidden="true"></i>The Market Brief Daily</a>\n'
            ' <button class="mb" type="button" aria-expanded="false" aria-controls="menu">Menu</button>\n'
            ' <nav class="menu" id="menu" aria-label="Main">' + "".join(out) +
            '<a class="sr" href="/search.html">Search</a><a class="ac" href="/contact.html">Contact</a></nav>\n</div></header>')


def footer():
    cols = "".join(f'\n  <div><h4>{t}</h4><ul>' + "".join(f'<li><a href="{h}">{n}</a></li>' for h, n in ls) + "</ul></div>" for t, ls in FOOT)
    return ('<footer><div class="wrap">\n <div class="top five">\n  <div><a class="brand" href="/"><i aria-hidden="true"></i>The Market Brief Daily</a>'
            '<p>Independent market research by Karlo Weeks, London.</p><p><a class="fs-link" href="/search.html">Search the site</a></p></div>' + cols +
            '\n </div>\n <div class="legal">© 2026 The Market Brief Daily. Educational research only, not investment advice or a recommendation to buy or sell any security. '
            'Backtested and simulated results are hypothetical and have inherent limitations. No client capital is managed.</div>\n</div></footer>')


def is_redirect(s): return "location.replace" in s and len(s) < 1500 or 'http-equiv="refresh"' in s and len(s) < 1500


def text(s): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


STOP = set("the and for that with this from are was were not but its has have had than then they their which when what who how into over under more most less one two three can could would should will may each any all also only same other such these those there here about after before between because being been your you our per out off very just does did".split())


def words(body):
    """Words used at least twice on the page, so search finds a page by its text and not only its headings."""
    c = Counter(w for w in re.findall(r"[a-z][a-z0-9&'-]{2,}|v5c|r2", text(re.sub(r"<(script|style|svg).*?</\1>", " ", body, flags=re.S)).lower()) if w not in STOP)
    return " ".join(w for w, n in c.most_common(260) if n > 1)


def main():
    files = sorted(p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*.html") if not p.relative_to(ROOT).as_posix().startswith(SKIP))
    index, locs, n = [], [], 0
    for f in files:
        p = ROOT / f; s = o = p.read_text(encoding="utf-8")
        if is_redirect(s): continue
        s = re.sub(r'<header class="hdr">.*?</header>', lambda m: header(f), s, count=1, flags=re.S)
        s = re.sub(r'<footer><div class="wrap">.*?</footer>', lambda m: footer(), s, count=1, flags=re.S)
        s = re.sub(r"mbd\.css\?v=\d+", f"mbd.css?v={V}", s)
        s = re.sub(r'\s*<script src="/assets/nav\.js[^>]*></script>', "", s)
        if 'class="hdr"' in s: s = s.replace("</head>", f'<script src="/assets/nav.js?v={V}" defer></script></head>', 1)
        if 'id="main"' not in s: s = re.sub(r'<main(?![^>]*\bid=)', '<main id="main"', s, count=1)  # skip link target
        for i, (sf, t) in enumerate(SEQ):
            if sf != f: continue
            s = re.sub(r'\s*<nav class="nextup".*?</nav>', "", s, flags=re.S)
            a = SEQ[i - 1] if i else None; b = SEQ[i + 1] if i + 1 < len(SEQ) else None
            nx = '\n<nav class="nextup" aria-label="More research"><div class="wrap">'
            nx += f'<a href="/{a[0]}"><span>Previous</span><b>{a[1]}</b></a>' if a else '<a href="/research.html"><span>Back to</span><b>All research</b></a>'
            nx += f'<a href="/{b[0]}"><span>Next</span><b>{b[1]}</b></a>' if b else '<a href="/research.html"><span>Back to</span><b>All research</b></a>'
            s = s.replace('<div class="split" id="institutional">', nx + '</div></nav>\n<div class="split" id="institutional">', 1)
        if s != o: p.write_text(s, encoding="utf-8"); n += 1
        if f in ("404.html", "search.html"): continue
        locs.append("" if f == "index.html" else f)
        title = text(re.search(r"<title>(.*?)</title>", s, re.S).group(1)).replace(" | The Market Brief Daily", "")
        d = re.search(r'<meta name="description" content="([^"]*)"', s)
        body = s[s.find("<main"):s.find("</main>")]
        heads = [text(h) for h in re.findall(r"<h[23][^>]*>(.*?)</h[23]>", body, re.S)][:40]
        index.append({"u": "/" + ("" if f == "index.html" else f), "t": title, "d": html.unescape(d.group(1)) if d else "", "s": section(f) or "Home", "h": " | ".join(heads)[:1500], "b": words(body)})
    g = (ROOT / "glossary.html").read_text(encoding="utf-8")
    for i, t, d in re.findall(r'<details class="gt" id="([^"]+)".*?<span class="tn">(.*?)</span>.*?<span class="sd">(.*?)</span>', g, re.S):
        index.append({"u": f"/glossary.html#{i}", "t": text(t), "d": text(d), "s": "Glossary", "h": ""})
    (ROOT / "data" / "search-index.json").write_text(json.dumps(index, ensure_ascii=False), encoding="utf-8")
    (ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
        "".join(f"  <url><loc>https://themarketbriefdaily.com/{l}</loc></url>\n" for l in locs) + "</urlset>\n", encoding="utf-8")
    print(f"{n} pages updated, {len(index)} pages indexed")


if __name__ == "__main__":
    main()
