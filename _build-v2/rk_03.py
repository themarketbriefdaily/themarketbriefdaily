from lessonkit import *
import numpy as np
# repricing gap (buckets): assets/liabilities repricing within
buckets=['0-3m','3-12m','1-5y','>5y']
RSA=[200,150,350,300];RSL=[400,250,150,100]  # total A=1000, L=900 ints... (non-int equity 100)
gap=[a-l for a,l in zip(RSA,RSL)];cum=np.cumsum(gap)
dNII=cum[1]*0.01  # 1y cumulative gap x 1%
# duration gap
A=1000;L=900;Eq=A-L;Da=4.0;Dl=2.0;y=.05
dgap=Da-(L/A)*Dl;dE=-dgap*A*0.01/(1+y);pct=dE/Eq*100
shocks=[-2,-1,0,1,2];deve=[-dgap*A*s/100/(1+y)/Eq*100 for s in shocks]
# hedge: pay-fixed swap to reduce gap to zero: need notional N with duration Ds=... receive-floating/pay-fixed has duration approx Dswap=Dfixed-Dfloat; use Dswap=4.0-0.25=3.75
Dsw=3.75;N=dgap*A/Dsw
body=r'''
<h2 id="source">Where interest rate risk comes from</h2>
<p>Banks fund themselves on one set of terms and lend on another. Deposits reprice or can be withdrawn quickly, while loans and securities are fixed for years. When rates move, the interest earned on assets and the interest paid on liabilities change by different amounts. <strong>Interest rate risk in the banking book</strong> (IRRBB) is the exposure of earnings and capital to such moves. It is distinct from the market risk of the trading book (Lesson 4), although the same instruments may be involved.</p>
<p>There are four sources:</p>
<ul>
<li><strong>Repricing risk:</strong> assets and liabilities reset at different times.</li>
<li><strong>Yield-curve risk:</strong> shifts that are not parallel, such as flattening or steepening.</li>
<li><strong>Basis risk:</strong> imperfect correlation between the reference rates on assets and liabilities (for instance, policy rate against a market rate).</li>
<li><strong>Optionality:</strong> prepayment of mortgages when rates fall, early withdrawal of deposits when rates rise, and caps and floors embedded in loans.</li>
</ul>
<h2 id="gap">The repricing gap: an earnings view</h2>
<p>The simplest tool sorts assets and liabilities into time buckets by their next repricing date. The gap is rate-sensitive assets minus rate-sensitive liabilities. Net interest income (NII) changes by the gap multiplied by the rate change.</p>
''' + F('Gap and income sensitivity',r'\Delta NII\approx GAP\times\Delta i','A negative gap means the bank is liability-sensitive: rising rates reduce NII. A positive gap means it is asset-sensitive.') + r'''
<div class="scroll"><table><thead><tr><th>Bucket</th><th>Rate-sensitive assets</th><th>Rate-sensitive liabilities</th><th>Gap</th><th>Cumulative gap</th></tr></thead><tbody>
@GAPROWS@</tbody></table></div>
''' + EX('Income sensitivity to a rate rise','Using the buckets above, estimate the change in net interest income over the next year if all rates rise by one percentage point.',
r'''<p>The cumulative one-year gap is \(@C1@\). \(\Delta NII\approx@C1@\times1\%=\) <strong>@DNII@</strong> (on assets of 1,000). A bank that is liability-sensitive over the first year loses income when rates rise.''','Net interest income falls by about @DNIIA@ for a 1 point rise') + r'''
<p>The gap is easy to compute and to explain, but it has limits. It ignores the value of positions beyond the horizon, assumes all items in a bucket reprice by the same amount, treats non-maturity deposits crudely, and misses optionality.</p>
<h2 id="duration">The duration gap: an economic value view</h2>
<p>A second approach measures the effect on the <strong>market value of equity</strong>. The value of a fixed-rate asset or liability falls when yields rise, by approximately its modified duration times the yield change. For the bank as a whole, the change in equity value depends on the <strong>duration gap</strong>:</p>
''' + F('Duration gap',r'DGAP=D_A-\frac{L}{A}D_L,\qquad \Delta E\approx-DGAP\times A\times\frac{\Delta y}{1+y}','If \(DGAP>0\), asset values fall more than liability values when yields rise, and equity falls. If \(DGAP<0\), equity gains.') + EX('Equity at risk from a rate rise','A bank has assets of 1,000 with duration 4.0 years and liabilities of 900 with duration 2.0 years, so equity is 100. Yields are 5%. What happens to equity if yields rise by 1 percentage point?',
r'''<p>\(DGAP=4.0-0.9\times2.0=@DG@\) years. \(\Delta E\approx-@DG@\times1{,}000\times0.01/1.05=\) <strong>@DE@</strong>, which is <strong>@PCT@%</strong> of equity of 100.''','A 1 point rise in yields cuts equity by about @PCTA@%') + CHART('ch-dg','Change in equity value for parallel yield shifts','Per cent of equity. Duration gap 2.2 years, equity 100.') + r'''
<p>The leverage from Lesson 1 magnifies the effect. A duration gap of only 2.2 years turns a one-point yield move into a fifth of equity. Regulators ask banks to report the <strong>change in economic value of equity</strong> (\(\Delta EVE\)) and in NII under six prescribed shock scenarios (parallel up and down, steepener, flattener, short-rate up and down). Under the Basel standards, a bank whose \(\Delta EVE\) in any scenario exceeds 15% of Tier 1 capital is flagged as an outlier.</p>
<h2 id="manage">Managing interest rate risk</h2>
<ul>
<li><strong>Change the balance sheet:</strong> shorten asset duration, lengthen liability duration, or match repricing dates.</li>
<li><strong>Use derivatives:</strong> a pay-fixed interest rate swap lowers asset duration. To neutralise a duration gap of @DG@ years on assets of 1,000 with a swap of duration 3.75 years, the notional needed is about <strong>@NOT@</strong>.</li>
<li><strong>Floors and caps, and hedging non-maturity deposits</strong> using a replicating portfolio of fixed-rate instruments.</li>
<li><strong>Limits and reporting:</strong> set limits on NII and EVE sensitivity, and stress for non-parallel and extreme shifts.</li>
</ul>
''' + CO('A caution','Hedging reduces one risk and may create others. A bank that hedged the accounting income effect but ignored the economic value effect, or the reverse, has moved risk rather than removed it. The sensitivity of non-maturity deposits (how fast deposit rates and balances respond) is the single largest modelling assumption in IRRBB, and it is a judgement.','warn')
rows=''.join(f'<tr><td>{b}</td><td>{a}</td><td>{l}</td><td>{g}</td><td>{c}</td></tr>' for b,a,l,g,c in zip(buckets,RSA,RSL,gap,cum))
body=fill(body,{'GAPROWS':rows,'C1':str(cum[1]),'DNII':f'{dNII:.1f}','DNIIA':f'{abs(dNII):.1f}','DG':f'{dgap:.1f}','DE':f'{dE:.1f}','PCT':f'{pct:.0f}','PCTA':f'{abs(pct):.0f}','NOT':f'{N:,.0f}'})
body+=CHARTLIB+BARJS('ch-dg',[f'{s:+d}%' if s else '0' for s in shocks],deve,"v.toFixed(0)+'%'",colors=['#118A5E','#118A5E','#7A8A84','#C28A2C','#C28A2C'])
lesson('risk-management','03','rk-03-interest-rate-risk','Interest Rate Risk',
 'Repricing gap, net interest income sensitivity, duration gap, economic value of equity, regulatory shock scenarios and hedging with swaps.',
 'How changes in rates affect a bank\'s earnings and its capital, measured two ways: the repricing gap for income, and the duration gap for economic value.',
 'A bank that borrows short and lends long makes money until rates rise.',
 [('source','Where it comes from'),('gap','The repricing gap'),('duration','The duration gap'),('manage','Managing the risk')],
 ['Identify the sources of interest rate risk in the banking book.','Compute a repricing gap and its effect on net interest income.','Compute a duration gap and the effect of a yield change on equity.','Describe regulatory EVE and NII scenarios.','Size a swap hedge for a duration gap.'],
 body,
 ['Interest rate risk comes from <strong>repricing, yield-curve, basis and option</strong> effects.','The <strong>gap</strong> gives the income effect: \\(\\Delta NII\\approx GAP\\times\\Delta i\\).','The <strong>duration gap</strong> gives the equity effect: \\(\\Delta E\\approx-DGAP\\times A\\,\\Delta y/(1+y)\\). Leverage magnifies it.','Hedge with <strong>swaps</strong> or rebalance the book, and watch both earnings and value.','<strong>Non-maturity deposit behaviour</strong> is the key judgement.'],
 [('A bank has a negative one-year gap. If rates rise, net interest income will…',['Rise','Fall','Stay the same','Double'],1,'More liabilities than assets reprice, so funding costs rise faster than income.'),
  ('A positive duration gap means equity falls when…',['Yields rise','Yields fall','Credit spreads narrow','Deposits grow'],0,'Assets lose more value than liabilities when yields rise.'),
  ('Why does leverage matter for duration risk?',['It lowers duration','A modest change in asset value is a large share of a thin equity base','It raises yields','It removes basis risk'],1,'Equity is the residual, so changes in asset value are magnified in percentage terms.')],
 ('/courses/rk-02-credit-risk.html','Credit Risk'),('/courses/rk-04-market-risk.html','Market Risk'))
print(gap,cum,dNII,dgap,dE,pct,N)
