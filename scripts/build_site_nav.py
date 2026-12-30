"""One definition of the site's menu, footer, 'next in research' links, sitemap and search index.
Edit NAV / FOOT / SEQ below, run `python scripts/build_site_nav.py`, and every page is updated."""
import html, json, re, subprocess
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP = ("_build", "outputs", "logs", "docs", "dataold", "hub-strategies", "assets", "scripts", "config", "node_modules")
V = "29"
NAV = [("Portfolio", "/portfolio.html"), ("Newsletter", "/newsletter.html"), ("Projects", "/projects.html"), ("Learn", "/learn.html"), ("Course", "/course.html"), ("About", "/about.html")]
FOOT = [
    ("Explore", [("/portfolio.html", "My portfolio"), ("/commentary.html", "Market commentary"), ("/newsletter.html", "Newsletter"), ("/projects.html", "Projects"), ("/learn.html", "Learn"), ("/course.html", "Course"), ("/about.html", "About Karlo")]),
    ("Useful", [("/what-the-price-assumes.html", "What the price assumes"), ("/methodology.html", "How I test ideas"), ("/fed-monitor.html", "Fed monitor"), ("/market-simulation.html", "Market simulation"), ("/glossary.html", "Glossary"), ("/tools/dcf.html", "DCF calculator"), ("/tracker.html", "Portfolio tracker")]),
    ("Contact", [("mailto:karlo.weeks@gmail.com", "Email"), ("https://www.linkedin.com/in/karloweeks/", "LinkedIn"), ("/disclaimer.html", "Disclaimer"), ("/disclaimer.html#privacy", "Privacy")]),
]
SEQ = [("project-transmedics.html", "TransMedics"), ("project-nvidia.html", "Nvidia"), ("project-staples.html", "Consumer staples"), ("project-shell.html", "Shell"), ("project-unilever.html", "Unilever"), ("project-harbour.html", "Project Harbour"),
       ("project-tracker.html", "Portfolio tracker"), ("project-regimes.html", "Equity-bond correlation"), ("quant/v5c.html", "v5c strategy"), ("quant/gotobi.html", "Gotobi strategy")]

MARK = ('<svg class="mk" width="32" height="27" viewBox="-1 1 50 41" aria-hidden="true"><path class="m2" d="M23 27L36 6L45 38" fill="none" stroke-width="6" stroke-linejoin="round" stroke-linecap="round"/>'
        '<path class="m1" d="M3 38L12 15L23 27" fill="none" stroke-width="6" stroke-linejoin="round" stroke-linecap="round"/></svg>')


def section(f):
    if f == "course.html": return "Course"
    if f.startswith(("courses/", "tools/", "learn", "glossary", "fed-monitor", "market-simulation")): return "Learn"
    if f == "portfolio.html" or f.startswith("commentary"): return "Portfolio"
    if f in ("tracker.html", "what-the-price-assumes.html"): return "Learn"
    if f == "newsletter.html" or f.startswith("posts/"): return "Newsletter"
    if f in ("about.html", "disclaimer.html"): return "About"
    if f.startswith(("quant/", "project", "posts")) or f == "methodology.html": return "Projects"
    return None


def header(f):
    sec = section(f)
    links = "".join(f'<a href="{h}"' + (' class="cr"' if n == "Course" else "") + (' aria-current="page"' if "/" + f == h else ' aria-current="true"' if n == sec else "") + f'>{n}</a>' for n, h in NAV)
    return ('<header class="hdr"><div class="wrap">\n <a class="brand" href="/">' + MARK + '<span>The Market Brief Daily</span></a>\n'
            ' <a class="mcr" href="/course.html">Course</a>\n <button class="mb" type="button" aria-expanded="false" aria-controls="menu">Menu</button>\n'
            ' <nav class="menu" id="menu" aria-label="Main">' + links + '<a class="sr" href="/search.html">Search</a></nav>\n</div></header>')


def footer():
    cols = "".join(f'\n  <div><p class="fh">{t}</p><ul>' + "".join(f'<li><a href="{h}">{n}</a></li>' for h, n in ls) + "</ul></div>" for t, ls in FOOT)
    return ('<footer><div class="wrap">\n <div class="top four">\n  <div><a class="brand" href="/">' + MARK + '<span>The Market Brief Daily</span></a>'
            '<p>Investment research by Karlo Weeks.</p></div>' + cols +
            '\n </div>\n <div class="legal">© 2026 The Market Brief Daily. For information and education only. Nothing here is advice or a recommendation to buy or sell. '
            'Investments can fall as well as rise. Backtested results are hypothetical. No client money is managed.</div>\n</div></footer>')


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
        s = re.sub(r"<body[^>]*>", lambda m: re.sub(r'\s*data-s="[^"]*"', "", m[0])[:-1] + f' data-s="{section(f) or "Home"}">', s, count=1)
        s = re.sub(r'\s*<script src="/assets/nav\.js[^>]*></script>', "", s)
        if 'class="hdr"' in s and f != "course.html": s = s.replace("</head>", f'<script src="/assets/nav.js?v={V}" defer></script></head>', 1)
        if 'id="main"' not in s: s = re.sub(r'<main(?![^>]*\bid=)', '<main id="main"', s, count=1)  # skip link target
        for i, (sf, t) in enumerate(SEQ):
            if sf != f: continue
            s = re.sub(r'\s*<nav class="nextup".*?</nav>', "", s, flags=re.S)
            a = SEQ[i - 1] if i else None; b = SEQ[i + 1] if i + 1 < len(SEQ) else None
            nx = '\n<nav class="nextup" aria-label="More projects"><div class="wrap">'
            nx += f'<a href="/{a[0]}"><span>Previous</span><b>{a[1]}</b></a>' if a else '<a href="/projects.html"><span>Back to</span><b>All projects</b></a>'
            nx += f'<a href="/{b[0]}"><span>Next</span><b>{b[1]}</b></a>' if b else '<a href="/projects.html"><span>Back to</span><b>All projects</b></a>'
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
