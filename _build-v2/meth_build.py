import sys; sys.path.insert(0,"/tmp")
from pagekit import page
CSS='''<style>
.lim{list-style:none;margin-top:18px;border-top:2px solid var(--ink)}.lim li{padding:14px 0;border-bottom:1px solid var(--hair);color:var(--ink2);max-width:78ch}.lim b{color:var(--ink);font-weight:600}
.stg{display:grid;border-top:2px solid var(--ink);margin-top:20px}.stg>div{display:grid;grid-template-columns:190px 1fr;gap:24px;padding:16px 0;border-bottom:1px solid var(--hair)}.stg b{display:flex;gap:10px;align-items:center}.stg i{width:9px;height:9px;background:var(--c)}.stg p{color:var(--ink2);max-width:70ch}
.pipe{display:grid;grid-template-columns:repeat(4,1fr);gap:0;margin-top:22px;border-top:2px solid var(--ink);border-left:1px solid var(--hair)}.pipe>div{padding:18px 18px 20px;border-right:1px solid var(--hair);border-bottom:1px solid var(--hair);position:relative}
.pipe .n{font:600 13px var(--sans);color:var(--brass);display:block;margin-bottom:6px}.pipe h3{font-size:17px;font-weight:600;margin:0 0 6px}.pipe p{font-size:14.5px;color:var(--ink2)}.pipe .g{display:block;margin-top:10px;font-size:13px;color:var(--ink);border-top:1px dashed var(--hair);padding-top:8px}.pipe .g b{color:#0E6B4A}
.q5{display:grid;grid-template-columns:repeat(5,1fr);border-top:2px solid var(--ink);margin-top:20px}.q5>div{padding:16px 16px 16px 0}.q5>div+div{padding-left:16px;border-left:1px solid var(--hair)}.q5 b{display:block;font-size:16px;margin-bottom:4px}.q5 span{font-size:14px;color:var(--ink2)}
table.t.l td,table.t.l th{text-align:left;vertical-align:top}.v{display:inline-block;font-size:12.5px;font-weight:600;padding:2px 9px;border:1px solid;white-space:nowrap}.v.p{color:#0E6B4A;border-color:#0E6B4A}.v.w{color:#8A5A00;border-color:#C28A2C;background:#FBF3E1}.v.f{color:#9A3B2E;border-color:#9A3B2E}.v.n{color:#5B6B65;border-color:#9AA8A3}
.two{display:grid;grid-template-columns:1fr 1fr;gap:36px}details.gl{border-bottom:1px solid var(--hair)}details.gl summary{cursor:pointer;padding:15px 0;font-weight:600;list-style:none;display:flex;justify-content:space-between;gap:16px}details.gl summary::after{content:"+";color:var(--brass);font-size:20px;line-height:1}details.gl[open] summary::after{content:"\\2212"}details.gl dl{padding:0 0 16px;display:grid;grid-template-columns:130px 1fr;gap:6px 20px;color:var(--ink2);font-size:15px;max-width:78ch}details.gl dt{color:var(--ink);font-weight:600}.glw{border-top:2px solid var(--ink);margin-top:20px}
.chk{list-style:none;margin-top:18px;columns:2;column-gap:40px}.chk li{padding:0 0 12px 30px;position:relative;break-inside:avoid;color:var(--ink2);font-size:15.5px}.chk li::before{content:"";position:absolute;left:0;top:4px;width:14px;height:14px;border:2px solid #118A5E}.chk li::after{content:"";position:absolute;left:4px;top:6px;width:6px;height:3px;border-left:2px solid #118A5E;border-bottom:2px solid #118A5E;transform:rotate(-45deg)}
@media(max-width:900px){.pipe{grid-template-columns:1fr 1fr}.q5{grid-template-columns:1fr 1fr}.q5>div{padding:14px 0!important;border-left:0!important;border-bottom:1px solid var(--hair)}.two{grid-template-columns:1fr}.chk{columns:1}}
@media(max-width:700px){.stg>div{grid-template-columns:1fr;gap:4px}.pipe{grid-template-columns:1fr}details.gl dl{grid-template-columns:1fr}}</style>'''
def v(k,t): return f'<span class="v {k}">{t}</span>'
def test(name,q,null,passed,mis): return f'<details class="gl"><summary>{name}</summary><dl><dt>Question</dt><dd>{q}</dd><dt>Assumes</dt><dd>{null}</dd><dt>A pass looks like</dt><dd>{passed}</dd><dt>How it misleads</dt><dd>{mis}</dd></dl></details>'
tests="".join([
 test("Newey-West t-statistic","Is the average return different from zero?","No average return, with daily returns that can be correlated or change in volatility.","A t-statistic above about 2, after allowing for correlation over 10 days.","Says nothing about how many designs were tried, so it flatters a strategy picked from a search."),
 test("Block bootstrap","How wide is the uncertainty around the Sharpe ratio?","Returns are resampled in runs of about 20 days, which keeps the correlation between neighbouring days.","A 95% interval that sits wholly above zero.","With few independent events the interval can look tighter than it should."),
 test("Alpha regression","Is there return left over once market exposure is removed?","Returns move with the index by a constant beta.","Positive alpha with a t-statistic above 2.","Beta that changes over time, as it does for a regime strategy, leaks into the alpha."),
 test("Deflated Sharpe ratio","Would the Sharpe survive for someone who tried many designs?","The best of many trials is expected to look good by chance, by an amount set by how different the trials were.","A deflated Sharpe that stays well above zero as the assumed spread of trials rises.","The number of trials is a judgement, so I show it across a range instead of one value."),
 test("Parameter heatmaps","Does the result need exact settings?","Neighbouring settings should give neighbouring results.","A broad plateau where every cell beats the benchmark, with the chosen setting not at the peak.","They test settings, not the idea. The design itself was built with the history in view."),
 test("Split-sample test","Do settings chosen early still work later?","Pick the best setting using the first half, then run it on the second half.","The later result is close to the earlier one and still beats the benchmark.","Only as independent as the two halves are. Markets are not."),
 test("Placebo calendars","Is it the calendar or just any set of days?","Random sets of the same number of days should show no edge.","The real calendar beats almost every random one. For Gotobi, none of 10,000.","A placebo that is too easy proves little, so the shifted-calendar test uses near-miss dates."),
 test("Leave one year out, bootstrap by year","Is one year or a few big days doing the work?","Drop each year in turn, and resample whole years.","The result holds with every year removed, and the interval excludes zero.","Years are few, so these intervals are wide by nature."),
 test("Wilcoxon and sign tests","Does the typical trade make money, not just the average?","Trade results are symmetric around zero.","Significant results here mean the edge is broad, not carried by a few large days.","Gotobi fails both, and the page says so. It is a payoff-shape edge, not a hit-rate edge.")])
sc=lambda a,b,c,d:f'<tr><td>{a}</td><td>{b}</td><td>{c}</td><td>{d}</td></tr>'
score="".join([
 sc("Average return above zero","t = 4.57 "+v("p","Pass"),"t = 3.36 "+v("p","Pass"),"Both are significant after allowing for correlation."),
 sc("Beats a random or passive baseline","Alpha 10.7% a year, t = 2.99 "+v("p","Pass"),"0 of 10,000 placebo calendars beat it "+v("p","Pass"),"Alpha is measured against the S&amp;P 500."),
 sc("Lead over the benchmark Sharpe","+0.25, p = 0.059 "+v("w","Not proven"),"Not applicable "+v("n","n/a"),"Likely, but not significant at 5%."),
 sc("Survives many-trials correction","0.98, 0.72 or 0.06 by assumption "+v("w","Depends"),"Not applicable "+v("n","n/a"),"Robust only if the designs tried were similar."),
 sc("Robust to settings","All 50 variations beat the index "+v("p","Pass"),"Shifting the calendar removes the edge "+v("p","Pass"),"Settings are not at a peak."),
 sc("Not driven by one period","Split-sample 1.05 against 0.78 "+v("p","Pass"),"Leave-one-year-out t from 2.64 to 3.55 "+v("p","Pass"),"The split tests settings, not the design."),
 sc("Typical trade also positive","Not applicable "+v("n","n/a"),"Wilcoxon p = 0.132; sign test p = 0.188 "+v("f","Fails"),"The edge comes from a minority of large days."),
 sc("Still working recently","Ahead in 53% of rolling three-year windows "+v("w","Mixed"),"2026 averages +0.45 pips "+v("w","Weak"),"Weak recent years are why Gotobi is only paper traded.")])
blocks=CSS+f'''
<div class="blk" id="questions"><h2>Five questions every result has to answer</h2><p class="lead">Each strategy page is organised around these. If a question can't be answered, the page says so.</p>
<div class="q5"><div><b>Could it be luck?</b><span>Significance tests and placebo runs.</span></div><div><b>Is it real money?</b><span>One-day delay and costs charged on every trade.</span></div><div><b>Does it need exact settings?</b><span>Every neighbouring setting is run.</span></div><div><b>Is one period carrying it?</b><span>Leave-one-year-out and split-sample.</span></div><div><b>Is it still working?</b><span>Rolling windows and paper trading.</span></div></div></div>

<div class="blk" id="pipeline"><h2>From idea to published</h2><p class="lead">Work moves through seven steps. A strategy that fails a gate stays unpublished, or is published as retired with the reason.</p>
<div class="pipe">
<div><span class="n">1</span><h3>Write the rules</h3><p>Entry, exit, sizing and costs are written down before any result is seen.</p><span class="g"><b>Gate:</b> rules and source are stated</span></div>
<div><span class="n">2</span><h3>Build the backtest</h3><p>Signals are traded the next day, never the day they are computed.</p><span class="g"><b>Gate:</b> look-ahead audit</span></div>
<div><span class="n">3</span><h3>Charge the costs</h3><p>Spreads, fees and financing on every trade, with a cost range shown.</p><span class="g"><b>Gate:</b> edge survives realistic costs</span></div>
<div><span class="n">4</span><h3>Test significance</h3><p>Is the result bigger than chance, allowing for correlation?</p><span class="g"><b>Gate:</b> t-statistics and baselines</span></div>
<div><span class="n">5</span><h3>Try to break it</h3><p>Move the settings, drop each year, shift the dates, raise the costs.</p><span class="g"><b>Gate:</b> no single setting or year carries it</span></div>
<div><span class="n">6</span><h3>Run it forward</h3><p>Paper trade or demo trade on live prices, with review points fixed in advance.</p><span class="g"><b>Gate:</b> reviews at 2, 30 and 70 trades</span></div>
<div><span class="n">7</span><h3>Publish and revisit</h3><p>Results, failures and limits go on the page together, and are updated.</p><span class="g"><b>Gate:</b> corrections are marked, never silent</span></div>
<div><span class="n">&#10003;</span><h3>Retire if it fails</h3><p>Failed work stays up, labelled retired, with what went wrong.</p><span class="g"><b>Example:</b> VP-MACD, retired November 2026</span></div>
</div></div>

<div class="blk" id="stages"><h2>What the stage labels mean</h2><p class="lead">Every piece of research carries one label, so you can tell at a glance how far it has been tested.</p>
<div class="stg">
<div><b style="--c:#8A9893"><i></i>Modelled</b><p>A valuation or deal model built from stated assumptions. Checked for arithmetic, not tested against outcomes. Examples: Project Harbour, Unilever, Shell.</p></div>
<div><b style="--c:var(--line)"><i></i>Backtested</b><p>Rules fixed in code, run on historical data with costs and a signal delay, then put through the tests below. Example: v5c.</p></div>
<div><b style="--c:var(--brass)"><i></i>Paper traded</b><p>Run forward on live prices in a simulated book, with review points written down before the first trade. Example: Gotobi USD/JPY.</p></div>
<div><b style="--c:var(--ink)"><i></i>Reviewed or retired</b><p>Looked at again after a period live, or stopped. Retired work stays published, with the reason it stopped.</p></div>
<div><b style="--c:#6F8FA6"><i></i>Simulated or research</b><p>Academic or exploratory work, or portfolios whose returns are simulated and do not reflect a live account.</p></div>
</div></div>

<div class="blk" id="audit"><h2>A worked example: auditing v5c</h2><p class="lead">When I audited v5c, some weights had used same-day information and no trading costs were charged. Fixing both cost it performance, and the published figures are the corrected ones.</p>
<div class="chart" id="ch-audit"><h3>Sharpe ratio after each fix</h3><div class="csub">v5c, 2008 to June 2026, in sterling. Hover for the annual return at each step.</div></div>
<div class="two"><div><h3 style="font-size:17px;margin:0 0 6px">The look-ahead fix</h3><p style="color:var(--ink2)">Weights set at a month end or by the daily de-risk rule used that same day's prices. A one-day lag means a signal can only be traded after it exists. This took the Sharpe ratio from 1.06 to 1.01.</p></div><div><h3 style="font-size:17px;margin:0 0 6px">The cost fix</h3><p style="color:var(--ink2)">The strategy turns over about 4.9 times its value a year, mostly in a 3x ETF. Charging trading costs of about 0.6% a year took the Sharpe ratio to 0.98 and the annual return from 21.5% to 20.8%.</p></div></div></div>

<div class="blk" id="placebo"><h2>A worked example: the placebo test</h2><p class="lead">Gotobi averages +1.65 pips a trade. Is that the payment-day calendar, or would any 554 days do? I ran the same trade on 10,000 random calendars of 554 ordinary business days.</p>
<div class="chart" id="ch-plac"><h3>Average pips per trade, after costs</h3><div class="csub">The random calendars average slightly below zero. None of the 10,000 reached the Gotobi average.</div></div>
<p style="color:var(--ink2);max-width:74ch">Shifting the real calendar by one or two business days gives between −0.43 and +0.30 pips, so the edge is tied to the payment dates. The tests that failed are on the scorecard too: the typical Gotobi trade is not significantly positive, and 2026 has been weak.</p></div>

<div class="blk" id="scorecard"><h2>Scorecard</h2><p class="lead">Every test run on the two backtested strategies, with the result as published and a plain verdict.</p>
<div class="scroll"><table class="t l"><thead><tr><th scope="col">What is tested</th><th scope="col"><a href="/quant/v5c.html">v5c</a></th><th scope="col"><a href="/quant/gotobi.html">Gotobi</a></th><th scope="col">Reading</th></tr></thead><tbody>{score}</tbody></table></div>
<p class="note">Pass means the result clears the usual bar for that test. It does not mean the strategy will keep working.</p></div>

<div class="blk" id="costs"><h2>How costs change the answer</h2><p class="lead">A result that only exists at zero cost is not a result. Each strategy page shows its own cost curve. This is v5c's.</p>
<div class="chart" id="ch-cost2"><h3>v5c Sharpe ratio as trading costs rise</h3><div class="csub">Cost per unit of turnover, in basis points. The S&amp;P 500 line is 0.73.</div></div></div>

<div class="blk" id="glossary"><h2>The tests in plain English</h2><p class="lead">What each test asks, what it assumes, and how it can mislead. Open any row.</p><div class="glw">{tests}</div></div>

<div class="blk" id="checklist"><h2>Before anything is published</h2>
<ul class="chk"><li>The rules and their source are stated, and any rule changed after seeing results is flagged.</li><li>Signals are traded after they exist, with the delay shown.</li><li>Costs are charged and a cost range is shown.</li><li>Every test above that applies has been run, and the failures are on the page.</li><li>Settings sit inside a plateau, not at a peak.</li><li>Proxies for missing history are labelled.</li><li>Live or paper results are shown beside the backtest, including bad ones.</li><li>Limits are written in plain words, not buried.</li></ul></div>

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
js='''
MBD.waterfall(document.getElementById('ch-audit'),{fmt:v=>v.toFixed(2),steps:[{label:'As first published',value:1.06,kind:'total',note:'22.5% a year, no lag, no costs'},{label:'One-day lag',value:-0.05,note:'21.5% a year'},{label:'Trading costs',value:-0.03,note:'20.8% a year'},{label:'Published figure',value:0.98,kind:'total',note:'20.8% a year, S&P 500 0.73'}]});
MBD.bar(document.getElementById('ch-plac'),{labels:['Random calendars, average','Random, 95th percentile','Random, best of 10,000','Gotobi calendar'],series:[{name:'pips per trade',color:'#9AA8A3',values:[-0.33,0.26,1.27,1.65],colors:['#9AA8A3','#9AA8A3','#9AA8A3','#118A5E']}],fmt:v=>(v>0?'+':'')+v.toFixed(2),valueLabels:true,highlight:3,maxBar:70});
MBD.line(document.getElementById('ch-cost2'),{x:[0,5,10,20,40],series:[{name:'v5c',color:'#118A5E',values:[1.01,1.00,0.98,0.96,0.92]},{name:'S&P 500',color:'#C28A2C',values:[0.73,0.73,0.73,0.73,0.73]}],fmt:v=>v.toFixed(2),xfmt:v=>v+' bp',xlabel:'Cost per unit of turnover, basis points'});
'''
page("methodology.html","Methodology","How each piece of research is built and tested: the seven-step pipeline, stage labels, worked examples, a scorecard of every test, and what the tests cannot show.",
 '<a href="/">Home</a> / Methodology',"How we test","How an idea becomes a published result, which tests it has to pass, and where the tests fall short. Read this before relying on any figure on the site.",
 "library-research.jpg","A research library",
 [("questions","Five questions"),("pipeline","The pipeline"),("stages","Stage labels"),("audit","Example: v5c audit"),("placebo","Example: placebo test"),("scorecard","Scorecard"),("costs","Costs"),("glossary","The tests explained"),("checklist","Checklist"),("limits","What tests cannot show"),("independence","Independence")],
 blocks,"Want the underlying data?","Ask for the returns and trade logs behind any page, and say what you cover.","Methodology%20enquiry",js=js,nav="Methodology")
