"""Market commentary: one JSON file per update in data/commentary/, named by date (YYYY-MM-DD.json).

To publish an update, add a new file and run:
    python scripts/build_commentary.py
Never edit an old file except to add a dated entry to its "corrections" list, which is shown at the top of its page.

Each file becomes a permanent page at /commentary/<date>.html. The newest one also fills the panel on the
portfolio page and the links on the home, newsletter, Fed monitor and Nvidia pages."""
import html, json, re
from datetime import date
from pathlib import Path

import build_site_nav

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "commentary"
OUT = ROOT / "commentary"
SITE = "https://themarketbriefdaily.com"
JS = '<script src="/assets/commentary.js?v=1" defer></script>'
esc = lambda s: html.escape(s, quote=True)


def day(d):
    d = date.fromisoformat(d)
    return f"{d.day} {d:%B %Y}"


def when(c): return f'<time datetime="{c["date"]}">{day(c["date"])}</time>'


def load():
    out = []
    for p in sorted(SRC.glob("*.json")):
        c = json.loads(p.read_text(encoding="utf-8"))
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}(-\d+)?", p.stem) and p.stem.startswith(c["date"]), f"{p.name}: the file name must start with the date inside it"
        assert c["headline"] and c["summary"] and c["tabs"], f"{p.name}: headline, summary and tabs are needed"
        c["url"] = f"/commentary/{p.stem}.html"; c["slug"] = p.stem
        out.append(c)
    assert out, "No commentary found"
    return sorted(out, key=lambda c: (c["date"], len(c["slug"]), c["slug"]), reverse=True)


def panel(c, side=""):
    tabs = "".join(f'<button type="button" role="tab" id="ct{i}" aria-controls="cp{i}" aria-selected="{"true" if i == 1 else "false"}"{"" if i == 1 else chr(32) + "tabindex=" + chr(34) + "-1" + chr(34)}>{t["title"]}</button>' for i, t in enumerate(c["tabs"], 1))
    pans = "".join(f'<div class="sp" role="tabpanel" id="cp{i}" aria-labelledby="ct{i}"{"" if i == 1 else " hidden"}><p>{t["text"]}</p><figure><figcaption>{t["caption"]}</figcaption>{t["card"]}</figure></div>' for i, t in enumerate(c["tabs"], 1))
    return f'<div class="six"><div><div class="st6" role="tablist" aria-label="Commentary topics" aria-orientation="vertical">{tabs}</div>{side}</div><div>{pans}</div></div>'


def sources(c):
    return '<div class="srcs">' + "".join(f'<div><b>{g["title"]}</b><ul>' + "".join(f'<li><a class="lk" href="{esc(u)}">{n}</a></li>' for u, n in g["links"]) + "</ul></div>" for g in c["sources"]) + "</div>"


def portfolio(cs):
    c, old = cs[0], cs[1:4]
    side = '<div class="erl">' + ("<b>Earlier updates</b>" + "".join(f'<a href="{o["url"]}">{when(o)}<span>{o["headline"]}</span></a>' for o in old) if old else "") + '<a class="all" href="/commentary.html">All commentary by date</a></div>'
    return (f'<section class="sec dkc" id="commentary"><div class="wrap">\n <div class="kick"><div><h2>Market commentary</h2><p class="dt">Updated {when(c)}</p></div><p>{c["summary"]}</p></div>\n {panel(c, side)}\n'
            f' <div class="hb"><a class="go" href="{c["url"]}">Read the full commentary</a></div>\n <p class="note">{c["note"]}</p>\n</div></section>')


def card(c):  # home page
    return f'<a class="cmt" href="{c["url"]}"><span>Market commentary<br>{when(c)}</span><div><b>{c["headline"]}</b><p>{c["summary"]}</p></div><em>Read it</em></a>'


def rows(cs):
    return '<div class="blist">' + "".join(f'<a class="row" style="grid-template-columns:170px 1fr" href="{c["url"]}">{when(c)}<div><h3>{c["headline"]}</h3><p>{c["summary"]}</p></div></a>' for c in cs) + "</div>"


def head(title, desc, path):
    t, d = esc(title), esc(desc)
    return (f'<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1">\n<title>{t} | The Market Brief Daily</title>\n'
            f'<meta name="description" content="{d}">\n<link rel="preload" href="/assets/fonts/instrument.woff2" as="font" type="font/woff2" crossorigin>\n<link rel="stylesheet" href="/assets/mbd.css?v=1">\n<link rel="icon" href="/assets/favicon.svg">\n'
            f'<link rel="canonical" href="{SITE}{path}"><meta property="og:type" content="article"><meta property="og:site_name" content="The Market Brief Daily"><meta property="og:title" content="{t}"><meta property="og:description" content="{d}">'
            f'<meta property="og:url" content="{SITE}{path}"><meta property="og:image" content="{SITE}/assets/og-image.png"><meta name="twitter:card" content="summary_large_image"></head>\n'
            '<body>\n<a class="vh skip" href="#main">Skip to content</a>\n<header class="hdr"></header>\n\n<main id="main">')


END = '\n</main>\n<footer><div class="wrap"></footer>\n{}</body></html>\n'


def page(cs, i):
    c = cs[i]; newer = cs[i - 1] if i else None; older = cs[i + 1] if i + 1 < len(cs) else None
    flag = f'<p class="flag">This is an earlier update. <a class="lk" href="{cs[0]["url"]}">Read the latest, {day(cs[0]["date"])}</a>.</p>' if i else ""
    fix = "".join(f'<p class="flag"><b>Correction, {day(x["date"])}:</b> {x["text"]}</p>' for x in c.get("corrections", []))
    nav = '<nav class="nextup" aria-label="More commentary"><div class="wrap">'
    nav += f'<a href="{older["url"]}"><span>Earlier, {day(older["date"])}</span><b>{older["headline"]}</b></a>' if older else '<a href="/commentary.html"><span>Back to</span><b>All commentary</b></a>'
    nav += f'<a href="{newer["url"]}"><span>Later, {day(newer["date"])}</span><b>{newer["headline"]}</b></a>' if newer else '<a href="/portfolio.html"><span>Back to</span><b>My portfolio</b></a>'
    return (head(c["headline"], c["summary"], c["url"]) +
            f'<div class="phead"><div class="wrap"><div class="crumb"><a href="/">Home</a> / <a href="/commentary.html">Market commentary</a></div><h1>{c["headline"]}</h1><p>{c["summary"]}</p><div class="pmeta">Karlo Weeks, {when(c)}</div>{flag}{fix}</div></div>\n'
            f'<section class="sec dkc" id="commentary"><div class="wrap">{panel(c)}</div></section>\n'
            f'<section class="sec"><div class="wrap cfull"><h2>The full commentary</h2>{"".join(c["full"])}<h2>Sources</h2>{sources(c)}<p class="note">{c["note"]} This page stays as it was written. Any correction is added at the top with its date.</p></div></section>\n'
            f'{nav}</div></nav>' + END.format(JS))


def archive(cs):
    years = {}
    for c in cs: years.setdefault(c["date"][:4], []).append(c)
    body = "".join(f'<h2 class="yr">{y}</h2>{rows(v)}' for y, v in years.items())
    return (head("Market commentary", "What has moved markets and what it means for the shares and funds I own. Every update is kept, with its date and sources.", "/commentary.html") +
            '<div class="phead"><div class="wrap"><div class="crumb"><a href="/">Home</a> / <a href="/portfolio.html">Portfolio</a></div><h1>Market commentary</h1><p>What has moved markets and what it means for the shares and funds I own. Every update is kept here as it was written.</p></div></div>\n'
            f'<section class="sec" style="padding-top:56px"><div class="wrap">{body}</div></section>' + END.format(""))


def fill(f, name, new):
    p = ROOT / f; s = p.read_text(encoding="utf-8"); a, b = f"<!-- commentary:{name} -->", f"<!-- /commentary:{name} -->"
    assert s.count(a) == 1 and s.count(b) == 1, f"{f}: markers for {name} are missing"
    s = s[:s.index(a) + len(a)] + new + s[s.index(b):]
    p.write_text(s, encoding="utf-8")


def main():
    cs = load(); c = cs[0]; OUT.mkdir(exist_ok=True)
    for i, x in enumerate(cs): (ROOT / x["url"][1:]).write_text(page(cs, i), encoding="utf-8")
    (ROOT / "commentary.html").write_text(archive(cs), encoding="utf-8")
    fill("portfolio.html", "panel", portfolio(cs))
    fill("index.html", "card", card(c))
    fill("newsletter.html", "list", rows(cs[:3]))
    link = lambda t: f'<a class="lk" href="{c["url"]}">{t}, {day(c["date"])}</a>'
    fill("fed-monitor.html", "link", link("My latest market commentary"))
    fill("project-nvidia.html", "link", link("My latest market commentary"))
    build_site_nav.main()
    print(f"{len(cs)} update(s). Latest: {day(c['date'])}, {c['headline']}")


if __name__ == "__main__":
    main()
