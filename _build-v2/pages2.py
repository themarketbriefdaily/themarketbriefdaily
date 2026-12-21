import sys; sys.path.insert(0,"/tmp")
from pagekit import page
LIM='<style>.lim{list-style:none;margin-top:18px;border-top:2px solid var(--ink)}.lim li{padding:14px 0;border-bottom:1px solid var(--hair);color:var(--ink2);max-width:78ch}.lim b{color:var(--ink);font-weight:600}.stg{display:grid;gap:0;border-top:2px solid var(--ink);margin-top:20px}.stg div{display:grid;grid-template-columns:190px 1fr;gap:24px;padding:16px 0;border-bottom:1px solid var(--hair)}.stg b{display:flex;gap:10px;align-items:center}.stg i{width:9px;height:9px;background:var(--c)}.stg p{color:var(--ink2);max-width:70ch}table.t.l td,table.t.l th{text-align:left}@media(max-width:700px){.stg div{grid-template-columns:1fr;gap:4px}}</style>'
m=LIM+'''
<div class="blk" id="stages"><h2>What the stage labels mean</h2><p class="lead">Every piece of research carries one label, so you can tell at a glance how far it has been tested.</p>
<div class="stg">
<div><b style="--c:#8A9893"><i></i>Modelled</b><p>A valuation or deal model built from stated assumptions. It has been checked for arithmetic, not tested against outcomes. Examples: Project Harbour, Unilever, Shell.</p></div>
<div><b style="--c:var(--line)"><i></i>Backtested</b><p>Rules fixed in code and run on historical data, with costs and a signal delay, then put through the significance and robustness tests below. Example: v5c.</p></div>
<div><b style="--c:var(--brass)"><i></i>Paper traded</b><p>Run forward on live prices in a simulated book, with review points written down before the first trade. Example: Gotobi USD/JPY.</p></div>
<div><b style="--c:var(--ink)"><i></i>Reviewed or retired</b><p>Looked at again after a period live, or stopped. Retired work stays published, with the reason it stopped.</p></div>
<div><b style="--c:#6F8FA6"><i></i>Simulated or research</b><p>Academic or exploratory work, or portfolios whose returns are simulated and do not reflect a live account.</p></div>
</div></div>

<div class="blk" id="backtest"><h2>How a backtest is built</h2>
<ul class="lim">
<li><b>Rules first.</b> The rules are written down and fixed in code before the test is run. Where a rule was changed after seeing results, the page says so.</li>
<li><b>No look-ahead.</b> A signal computed from a day's closing prices can only be traded the next day. When I audited v5c, some weights had used same-day information. Adding a one-day lag lowered its Sharpe ratio by about 0.05 before costs, and the published figures are the lagged ones.</li>
<li><b>Costs included.</b> Spreads, fund fees and financing are charged on every trade. Each page shows how the result changes as costs rise, and the point at which the edge disappears.</li>
<li><b>Proxies are labelled.</b> Where a fund did not exist in the early history, the page says what stands in for it.</li>
<li><b>Reproducible.</b> The rules and test scripts are kept, so every figure can be recomputed. Ask for the returns behind any page.</li>
</ul></div>

<div class="blk" id="tests"><h2>The tests, and what each one answers</h2><p class="lead">A good-looking backtest proves little. These tests ask whether the result could be luck, a quirk of one period, or an artefact of how it was built.</p>
<div class="scroll"><table class="t l"><thead><tr><th scope="col">Question</th><th scope="col">Test</th><th scope="col">Used on</th></tr></thead><tbody>
<tr><td>Is the average return really above zero, allowing for autocorrelation?</td><td>Newey-West t-statistic</td><td>v5c, Gotobi</td></tr>
<tr><td>How uncertain is the Sharpe ratio?</td><td>Stationary block bootstrap interval</td><td>v5c</td></tr>
<tr><td>Is the lead over the index real?</td><td>Bootstrap of the Sharpe difference; alpha regression against the S&amp;P 500</td><td>v5c</td></tr>
<tr><td>Has the search for a good design flattered the result?</td><td>Deflated Sharpe ratio, shown for several assumed trial spreads</td><td>v5c</td></tr>
<tr><td>Does the timing add anything beyond the asset mix?</td><td>Regression on fixed-weight holdings of the same assets</td><td>v5c</td></tr>
<tr><td>Does the result depend on exact settings?</td><td>Parameter heatmaps, cost and delay sensitivity, split-sample test</td><td>v5c</td></tr>
<tr><td>Is it the calendar, or any set of days?</td><td>10,000 random placebo calendars; the same trade on shifted dates</td><td>Gotobi</td></tr>
<tr><td>Is one year or a few big days doing the work?</td><td>Leave-one-year-out; bootstrap by year; Wilcoxon and sign tests</td><td>Gotobi</td></tr>
</tbody></table></div></div>

<div class="blk" id="limits"><h2>What the tests cannot show</h2>
<ul class="lim">
<li><b>Hindsight.</b> The strategy designs were made with the whole history in view. The split-sample test checks the settings, not the idea.</li>
<li><b>Multiple testing.</b> How many designs were tried matters, and nobody can count it exactly. The deflated Sharpe ratio is shown across a range of assumptions, and on v5c it moves from robust to weak across that range.</li>
<li><b>Free data.</b> Prices from free sources can differ from the prices a broker would fill at. Paper trading and demo accounts exist to measure the gap.</li>
<li><b>The future.</b> Only forward results can settle whether an edge persists. That is why review points for the paper-traded work are fixed in advance.</li>
</ul></div>

<div class="blk" id="independence"><h2>Independence, errors and corrections</h2>
<p>No piece is paid for and none is sponsored. If a page mentions an instrument or strategy, it is because the analysis pointed there.</p>
<p>When I get something wrong, I correct it in the next piece, mark the original with an erratum, and link between them. Published work is not silently edited. If you spot an error, email <a href="mailto:hello@marketbriefdaily.com">hello@marketbriefdaily.com</a> with what you found and the source.</p>
<p class="note">The earlier model-portfolio pages are simulated for education and do not reflect any live fund or account. Nothing on this site is investment advice. See the <a href="/disclaimer.html">full disclaimer</a>.</p></div>
'''
page("methodology.html","Methodology","How each piece of research is built and tested: stage labels, backtest rules, significance tests and what the tests cannot show.",
 '<a href="/">Home</a> / Methodology',"How we test","What each stage label means, how the backtests are built and which tests every strategy has to pass. Read this before relying on any figure on the site.",
 "library-research.jpg","A research library",
 [("stages","Stage labels"),("backtest","Building a backtest"),("tests","The tests"),("limits","What tests cannot show"),("independence","Independence and errors")],
 m,"Want the underlying data?","Ask for the returns and trade logs behind any page, and say what you cover.","Methodology%20enquiry",nav="Methodology")
print("ok")
