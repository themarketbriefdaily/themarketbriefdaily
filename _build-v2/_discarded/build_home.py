import json,html
from pagekit import *
exec(open("items.py").read())
D=json.load(open("data/audited.json"))
a=D["all"]
rows="".join(f'<a class="rrow" data-k="{k}" href="{h}"><span class="k">{k}</span><div><h3>{html.escape(t)}</h3><p>{html.escape(s)}</p></div><span class="st">{st}</span></a>' for t,k,h,_,s,st in ITEMS)
latest="".join(f'<a href="{h}"><b>{k}</b>{html.escape(t)}</a>' for t,k,h,_,s,st in ITEMS[6:10])
posts=[("posts/2026-05-28-structural-inflation-unanchored-central-banker","assets/images/posts/hi/","The unanchored central banker","May 2026"),
 ("posts/2026-02-11-japan-pm-us-stocks","assets/images/posts/japan-pm-us-stocks.jpg","What Japan's new prime minister means for US stocks","Feb 2026"),
 ("posts/2026-02-09-druckenmiller-shadow","assets/images/posts/druckenmiller-shadow.jpg","Druckenmiller's shadow","Feb 2026")]
cards="".join(f'<a class="card" href="/{h}.html"><img src="/{i}" alt="" loading="lazy"><div><small>{d}</small><h3>{t}</h3></div></a>' for h,i,t,d in posts if not i.endswith("/hi/"))
body=head("Independent research, tested in the open","Independent investment research by Karlo Weeks: systematic strategies, company valuations and macro briefs, each with its tests and limits published.")+header("")+f'''
<section class="hero" style="background-image:url(/assets/images/editorial-pull.jpg)"><div class="wrap">
<h1>Independent research, tested in the open.</h1>
<p class="lead">Systematic strategies, company valuations and macro briefs from a London analyst. Every claim comes with the test behind it and the limits it has.</p>
<div class="acts"><a class="btn" href="/research.html">Read the research</a><a class="btn line" href="/methodology.html">How we test</a></div>
<div class="herostats"><div><b>{a["sharpe"]:.2f}</b><span>v5c Sharpe, after costs (S&amp;P 500 {a["b_sharpe"]:.2f})</span></div><div><b>10,000</b><span>placebo calendars run on Gotobi</span></div><div><b>14</b><span>published pieces of research</span></div></div>
</div></section>
<div class="latest"><div class="wrap"><span style="color:#5B6B65">Latest</span>{latest}</div></div>
<section class="sec"><div class="wrap"><div class="flag"><div>
<h2>The flagship: v5c</h2><p class="sub">A volatility-targeted allocation that cuts equity risk when the VIX curve inverts. Tested with a one-day execution lag and trading costs. 2008 to June 2026, in sterling.</p>
<div class="pill" role="group" aria-label="Period"><button aria-pressed="true" data-p="all">Since 2008</button><button aria-pressed="false" data-p="10y">10 years</button><button aria-pressed="false" data-p="5y">5 years</button><button aria-pressed="false" data-p="3y">3 years</button></div>
<table class="tbl" id="fs"><thead><tr><th></th><th>v5c</th><th>S&amp;P 500</th></tr></thead><tbody></tbody></table>
<a class="btn dk" href="/quant/v5c.html">Full factsheet and tests</a></div>
<div class="chart" style="margin:0"><h4>Growth of £1</h4><div class="csub">v5c against the S&amp;P 500 in sterling, log scale. Backtest, net of costs.</div><div class="leg"><span><i style="background:#118A5E"></i>v5c</span><span><i style="background:#C28A2C"></i>S&amp;P 500</span></div><div id="hc"></div></div></div></div></section>
<section class="sec alt"><div class="wrap"><h2>Research index</h2><p class="sub">Strategies with their evidence, company valuations and macro briefs.</p>
<div class="filters" id="flt">{"".join(f'<button aria-pressed="{"true" if k=="All" else "false"}" data-k="{k}">{k}</button>' for k in ["All","Strategies","Company","Portfolios","AI","Macro"])}</div>
<div class="rlist" id="rl">{rows}</div></div></section>
<section class="sec"><div class="wrap"><h2>Recent briefs</h2><p class="sub">Shorter notes on markets and macro.</p><div class="cardgrid">{cards}</div><p style="margin-top:22px"><a href="/posts.html" style="color:#0E3B30;font-weight:600">All briefs</a></p></div></section>
<section class="split"><div class="im" style="background-image:url(/assets/images/glass-tower.jpg)"></div><div class="tx"><h2>Built for professional readers</h2><p>Research for allocators and analysts who want the method, not just the conclusion. Each piece publishes its data, its tests and where it can fail.</p><div><a class="btn" href="/contact.html">Talk to me</a></div></div></section>
<section class="sec alt" id="subscribe"><div class="wrap"><h2>Get new research by email</h2><p class="sub">One email when something new is published. No marketing, unsubscribe at any time.</p>
<form class="sub-form" action="https://marketbriefdaily.substack.com/subscribe" method="get" target="_blank"><input type="email" name="email" placeholder="Email address" aria-label="Email address" required><button class="btn dk" type="submit">Subscribe</button></form></div></section>
{FOOT.replace("</body></html>","")}{SCRIPTS}
<script>
(function(){{var D={json.dumps({k:D[k] for k in ("weekly","all","10y","5y","3y")})};
var hc=document.getElementById("hc"),wk=D.weekly;MBD.line(hc,{{x:wk.d,series:[{{name:"v5c",v:wk.v,color:"#118A5E"}},{{name:"S&P 500",v:wk.b,color:"#C28A2C"}}],log:true,h:300,step:4,yfmt:function(v){{return "£"+v.toFixed(v<10?1:0)}},tfmt:MBD.fmtDate,label:"Growth of one pound"}});
function row(l,a,b){{var tr=document.createElement("tr");[l,a,b].forEach(function(t){{var td=document.createElement("td");td.textContent=t;tr.appendChild(td)}});return tr}}
function setP(p){{var s=D[p],tb=document.querySelector("#fs tbody");tb.textContent="";var P=MBD.pct;
tb.appendChild(row("Annual return",P(s.cagr),P(s.b_cagr)));tb.appendChild(row("Volatility",P(s.vol),P(s.b_vol)));tb.appendChild(row("Sharpe ratio",s.sharpe.toFixed(2),s.b_sharpe.toFixed(2)));tb.appendChild(row("Worst drawdown",P(s.mdd),P(s.b_mdd)))}}
setP("all");document.querySelectorAll(".pill button").forEach(function(b){{b.onclick=function(){{document.querySelectorAll(".pill button").forEach(function(x){{x.setAttribute("aria-pressed",x===b)}});setP(b.dataset.p)}}}});
var fl=document.querySelectorAll("#flt button");function filt(k){{fl.forEach(function(b){{b.setAttribute("aria-pressed",b.dataset.k===k)}});document.querySelectorAll("#rl .rrow").forEach(function(r){{r.style.display=(k==="All"||r.dataset.k===k)?"":"none"}})}}
fl.forEach(function(b){{b.onclick=function(){{filt(b.dataset.k)}}}});}})();
</script></body></html>'''
open("index.html","w").write(body)
print(len(body))
