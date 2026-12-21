from lessonkit import *
W=.09; IC0=1000.0
def val(fade_years, roic0=.18, g_hi=.05, g_lo=.03, hz=8, persist=False):
    ic=IC0; v=IC0; path=[]
    for t in range(1,hz+1):
        roic=roic0 if persist else roic0+(W-roic0)*min(t,fade_years)/fade_years
        ep=(roic-W)*ic; v+=ep/(1+W)**t; path.append(roic); ic*= (1+g_hi)
    # terminal EP at year hz+1
    roic_T=roic0 if persist else W
    epT=(roic_T-W)*ic
    v+=epT/(W-g_lo)/(1+W)**hz
    return v,path
v_fade,path=val(8); v_pers,_=val(8,persist=True); v_none,_=val(1); 
v_half,_=val(4)
x=list(range(1,9))
body=r'''
<h2 id="from-strategy">From strategy to numbers</h2>
<p>Every valuation model in this course is only as good as the forecasts that feed it. A forecast is a claim about the future of a business, so it has to rest on an understanding of the <strong>business environment</strong>: what the firm sells, to whom, against whom, and why it should earn more, or less, than its cost of capital.</p>
<p>Value comes from one place in the residual income view: earning a return on invested capital above the cost of capital. The first job of forecasting is therefore to decide <em>how much excess return the firm earns, and for how long</em>.</p>
<ul>
<li><strong>Industry structure.</strong> Porter's five forces (rivalry, entrants, substitutes, buyer power and supplier power) set the ceiling on industry profitability. An industry with low entry barriers and powerful buyers will pull returns toward the cost of capital.</li>
<li><strong>Competitive position.</strong> Within an industry, a firm earns excess returns through cost leadership or differentiation. The test is whether the advantage is <em>durable</em>: scale, switching costs, network effects, brands, regulation or proprietary technology.</li>
<li><strong>Value chain.</strong> Where does the firm capture margin, and where do suppliers or customers capture it? A firm that sits at a chokepoint can hold margins; one that is squeezed between concentrated suppliers and customers cannot.</li>
</ul>
<h2 id="accounting">Accounting analysis before forecasting</h2>
<p>Forecasts start from reported numbers, so reported numbers must first be made comparable and free of distortion. The standard steps are:</p>
<ol>
<li><strong>Separate operating from financing.</strong> Reformat the balance sheet into invested capital and net debt (Lesson 2), and the income statement into operating profit after tax and net financial expense. Forecast operations first, then financing.</li>
<li><strong>Normalise one-offs.</strong> Restructuring charges, disposal gains and impairments are not the earnings stream the firm will keep generating. Strip them out of the base, but ask whether they recur so often that they are really an operating cost.</li>
<li><strong>Treat leases and pensions consistently.</strong> Capitalising leases moves debt-like obligations onto the balance sheet and changes both margins and invested capital. Compare firms on one basis.</li>
<li><strong>Judge accounting quality.</strong> Aggressive revenue recognition or capitalised costs inflate the base year. Lesson 10 of Advanced Financial Accounting covers the warning signs.</li>
</ol>
''' + r'''
<h2 id="drivers">The forecasting drivers</h2>
<p>A forecast is built from a small set of drivers that can be explained and checked. Return on equity decomposes into them (the DuPont identity), and the same logic works at the level of the whole firm:</p>
''' + F('DuPont decomposition',r'ROE=\underbrace{\frac{NI}{Sales}}_{\text{margin}}\times\underbrace{\frac{Sales}{Assets}}_{\text{asset turnover}}\times\underbrace{\frac{Assets}{Equity}}_{\text{leverage}}',
'Operating return on invested capital drops the leverage term: ROIC = NOPAT margin × invested-capital turnover. Forecasting margin and turnover separately is more transparent than forecasting ROE directly.') + r'''
<p>The forecast then runs in four steps: forecast <strong>sales growth</strong>, forecast the <strong>operating margin</strong>, forecast the <strong>capital needed</strong> to support the sales (the turnover), and finally derive free cash flow and residual income. Growth costs money: a firm that grows quickly at a high capital intensity may produce little free cash flow even when profitable.</p>
<h2 id="fade">Competitive advantage fades</h2>
<p>The strongest empirical regularity in forecasting is <strong>mean reversion</strong>. Firms with returns far above or below the cost of capital tend, on average, to move back toward it, because competition competes away excess profit and weak firms restructure or exit. Studies of profitability persistence find that reversion is gradual: above-average returns can last many years, but they rarely last for ever.</p>
<p>That is why a sensible forecast has three phases: an explicit period reflecting the firm's actual position, a <strong>fade period</strong> in which return on capital moves toward the cost of capital, and a terminal period in which residual income is small or zero. The assumption about the fade is often worth more than every other forecasting choice combined.</p>
<div class="chart"><h3>Return on invested capital under three views of the future</h3><div class="csub">ROIC starts at 18%, cost of capital 9%. Years 1 to 8.</div><div id="ch-fade"></div></div>
''' + EX('What is the advantage worth?','A firm has invested capital of 1,000, an ROIC of 18% and a WACC of 9%. Capital grows at 5% a year for eight years, then 3% for ever. Value it under three assumptions about the advantage: (a) it fades linearly to the WACC over eight years, (b) it fades over four years, (c) it persists for ever.',
r'''<p>Value is invested capital plus the present value of economic profit, \((ROIC_t-WACC)\times IC_{t-1}\).</p>
<p><strong>(a) Eight-year fade:</strong> value of <strong>@VA@</strong>, or @VAP@ times invested capital. <strong>(b) Four-year fade:</strong> <strong>@VB@</strong>. <strong>(c) Permanent advantage:</strong> <strong>@VC@</strong>, with terminal economic profit growing at 3%.</p>
<p>Moving from a four-year to an eight-year fade adds @D1@. Assuming the advantage never fades adds a further @D2@ on top. The competitive-advantage period, not the headline ROIC, carries the valuation.''','Fade length changes value by roughly @PCT@% between the permanent and eight-year cases') + r'''
<h2 id="scenarios">Scenarios and sanity checks</h2>
<p>A single point forecast hides how uncertain the inputs are. Good practice is to build a <strong>base, a bull and a bear case</strong> with explicit, named drivers (for example market growth, share, price, and input costs) and to weight them with stated probabilities. The weights are judgement; stating them makes that judgement visible and testable.</p>
<ul>
<li><strong>Compare to history.</strong> Is forecast growth faster than the firm or its industry has ever achieved? Hockey-stick forecasts, flat for two years and then steep, are the most common failure.</li>
<li><strong>Compare to the market.</strong> The price embeds expectations. Reverse the valuation to see what growth and margin the market is paying for, then ask whether those are reasonable.</li>
<li><strong>Check the implied economics.</strong> Does the forecast imply a margin above any competitor, or capital turnover the industry has never reached? Does reinvestment match the growth being assumed?</li>
<li><strong>Beware anchoring on consensus.</strong> Consensus forecasts are informative, but they are systematically optimistic in the long run. Treat them as an input, not the answer.</li>
</ul>
'''
for k,v in {'VA':f'{v_fade:,.0f}','VAP':f'{v_fade/IC0:.2f}','VB':f'{v_half:,.0f}','VC':f'{v_pers:,.0f}','D1':f'{v_fade-v_half:,.0f}','D2':f'{v_pers-v_fade:,.0f}','PCT':f'{(v_pers/v_fade-1)*100:.0f}'}.items(): body=body.replace('@'+k+'@',v)
pa=[round(p*100,2) for p in path]
half=[round((.18+(W-.18)*min(t,4)/4)*100,2) for t in x]
body+='''<script src="/assets/mbd-charts.js?v=2"></script><script>MBD.line(document.getElementById('ch-fade'),{x:%s,series:[{name:'Cost of capital',color:'#7A8A84',values:[9,9,9,9,9,9,9,9]},{name:'Persists',color:'#C28A2C',values:%s},{name:'Fades over 8 years',color:'#118A5E',values:%s},{name:'Fades over 4 years',color:'#0E2A23',values:%s}],fmt:function(v){return v.toFixed(0)+'%%'},xlabel:'Year',xfmt:function(v){return v}});</script>'''%(x,[18]*8,pa,half)
lesson('equity-analysis','06','equity-analysis-06-forecasting','Forecasting and Business Environment Analysis',
 'Turning industry structure and accounting analysis into forecasts: drivers, DuPont, mean reversion of returns, the competitive-advantage period and scenarios.',
 'Valuation is only as good as the forecast. This lesson links industry and competitive analysis to the numbers, builds a driver-based forecast, and shows why the length of the competitive advantage matters more than almost any other input.',
 'The question is not "how profitable is this firm?" but "how long will it stay more profitable than its cost of capital?"',
 [('from-strategy','From strategy to numbers'),('accounting','Accounting analysis'),('drivers','The forecasting drivers'),('fade','Competitive advantage fades'),('scenarios','Scenarios and sanity checks')],
 ['Link industry structure and competitive position to the excess return a firm can earn.','Prepare reported accounts for forecasting by separating operations from financing and normalising one-offs.','Build a driver-based forecast using the DuPont decomposition.','Model mean reversion of returns and value the competitive-advantage period.','Stress-test forecasts with scenarios and reality checks.'],
 body,
 ['Value comes from <strong>excess return on capital</strong>. Forecasting decides how large it is and how long it lasts.','Make the accounts <strong>comparable first</strong>: separate operating from financing, normalise one-offs, treat leases consistently.','Forecast through <strong>margin, turnover and growth</strong>, and remember growth consumes capital.','Returns <strong>revert toward the cost of capital</strong>. The length of the fade usually dominates the valuation.','Use scenarios, history and market-implied expectations as checks.'],
 [('Which forecast structure best reflects what research shows about profitability?',['Hold current ROIC constant for ever','Explicit period, a fade toward the cost of capital, then a small terminal residual income','Assume ROIC doubles in the long run','Use the industry average from year 1'],1,'Excess returns tend to be competed away gradually, so a fade phase is the sensible middle ground.'),
  ('A firm\'s ROE rises because it takes on more debt. Which DuPont term changed?',['Net margin','Asset turnover','Leverage','None'],2,'Higher assets-to-equity is the leverage term. Operating ROIC is unaffected by financing.'),
  ('Why is a consensus forecast not a safe terminal assumption?',['Consensus is always too low','It is informative but tends to be optimistic over long horizons','Consensus ignores earnings','It is not public'],1,'Analyst forecasts are informative but show long-horizon optimism, so they should be an input, not the conclusion.')],
 ('/courses/equity-analysis-05-reconciliation.html','Reconciliation of Valuation Models'),('/courses/equity-analysis-07-ohlson.html','The Ohlson Model and Forward Earnings Growth'))
print(v_fade,v_half,v_pers,v_none)
