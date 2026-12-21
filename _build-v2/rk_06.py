from lessonkit import *
exp=[('Government bonds (domestic, AAA)',200,0),('Residential mortgages (low LTV)',300,35),('Corporate loans (unrated)',400,100),('Retail unsecured lending',100,75)]
rwa=sum(a*w/100 for _,a,w in exp);tot=sum(a for _,a,_ in exp)
cet1=50.0;t1=60.0;tc=75.0
r_cet1=cet1/rwa*100;r_t1=t1/rwa*100;r_tc=tc/rwa*100;lev=t1/tot*100
req_cet=4.5+2.5;surplus=cet1-req_cet/100*rwa
loss=24;cet_after=(cet1-loss);rwa_after=rwa-loss*1.0;r_after=cet_after/rwa_after*100
rows=''.join(f'<tr><td>{n}</td><td>{a}</td><td>{w}%</td><td>{a*w/100:.0f}</td></tr>' for n,a,w in exp)
body=r'''
<h2 id="why">Why capital</h2>
<p>Equity capital is the buffer that absorbs losses before depositors and other creditors are hurt. Banks would hold too little of it on their own, because shareholders keep the upside and the cost of failure falls partly on the public. Regulators therefore set minimum capital relative to the risk of the bank's assets. The central idea is <strong>risk-weighted assets (RWA)</strong>: each exposure is scaled by a weight reflecting its risk, and capital is required as a percentage of the total.</p>
''' + F('Capital ratio',r'\text{Capital ratio}=\frac{\text{Regulatory capital}}{\text{Risk-weighted assets}}') + r'''
<h2 id="basel">From Basel I to Basel III</h2>
<div class="scroll"><table><thead><tr><th>Accord</th><th>Main features</th></tr></thead><tbody>
<tr><td>Basel I (1988)</td><td>Simple credit-risk weights (0%, 20%, 50%, 100%) and a minimum total capital ratio of 8% of RWA. Easy to apply, crude, and open to regulatory arbitrage.</td></tr>
<tr><td>Basel II (2004)</td><td>Three pillars: minimum capital (credit, market and operational risk), supervisory review, and market discipline through disclosure. Allowed banks to use internal ratings (IRB).</td></tr>
<tr><td>Basel III (2010 onward)</td><td>Response to the 2007 to 2009 crisis: higher and better-quality capital, buffers, a leverage ratio, liquidity standards (Lesson 5), and surcharges for systemic banks. Later revisions limit the use of internal models.</td></tr></tbody></table></div>
<p>Basel standards are agreed by the Basel Committee on Banking Supervision and have no legal force until national authorities adopt them; in the UK, through the Prudential Regulation Authority (PRA), and in the euro area through the EU framework. Timing and details differ by jurisdiction, so always check the current local rules.</p>
<h2 id="stack">The capital stack</h2>
<p>Basel III defines capital in layers, in order of loss-absorbing quality:</p>
<ul>
<li><strong>Common Equity Tier 1 (CET1):</strong> ordinary shares and retained earnings, after deductions such as goodwill. The best-quality capital.</li>
<li><strong>Additional Tier 1 (AT1):</strong> perpetual instruments that can be written down or converted when capital is low.</li>
<li><strong>Tier 2:</strong> subordinated debt that absorbs losses in resolution.</li>
</ul>
<div class="chart"><h3>Minimum capital requirements as a percentage of RWA</h3><div class="csub">Basel III minimums, then with the 2.5% capital conservation buffer.</div><div id="ch-cap"></div></div>
<p>The minimums are 4.5% CET1, 6% Tier 1 and 8% total capital. On top sit buffers that must be met with CET1: a <strong>capital conservation buffer</strong> of 2.5%, a <strong>countercyclical buffer</strong> (0 to 2.5%, set by national authorities when credit grows too fast), and for the largest banks a <strong>G-SIB surcharge</strong> of 1% to 3.5%. A bank that falls into its buffers faces automatic limits on dividends, buybacks and bonuses (the maximum distributable amount, MDA), which makes the buffers usable in a downturn without triggering failure.</p>
<h2 id="rwa">Computing risk-weighted assets</h2>
<p>In the <strong>standardised approach</strong>, weights are set by the regulator according to asset class and, for some, external rating or loan-to-value. In the <strong>internal ratings-based (IRB) approach</strong>, the bank's own estimates of PD, LGD and EAD (Lesson 2) feed a regulatory formula. Market risk and operational risk have their own measures, which are converted to RWA equivalents.</p>
''' + EX('Capital ratios for a small bank','A bank has the exposures below. It has CET1 capital of 50, Tier 1 of 60 and total capital of 75. Compute its ratios and its headroom over the CET1 requirement including the 2.5% conservation buffer, and its leverage ratio.',
r'''<div class="scroll"><table><thead><tr><th>Exposure</th><th>Amount</th><th>Risk weight</th><th>RWA</th></tr></thead><tbody>@ROWS@<tr><td><strong>Total</strong></td><td><strong>@TOT@</strong></td><td></td><td><strong>@RWA@</strong></td></tr></tbody></table></div>
<p>CET1 ratio \(=50/@RWA@=@RC@\%\); Tier 1 ratio \(@RT@\%\); total capital ratio \(@RTC@\%\). All three exceed the minimums (4.5%, 6%, 8%).</p>
<p>The CET1 requirement with the conservation buffer is 7.0%, or @REQ@ of capital, so the headroom is about <strong>@SUR@</strong>. The <strong>leverage ratio</strong> is Tier 1 divided by total (unweighted) exposure: \(60/@TOT@=@LEV@\%\), above the 3% minimum.''','CET1 ratio @RC@%, headroom of @SUR@ over a 7% requirement') + r'''
<h2 id="leverage">The leverage ratio</h2>
<p>Risk weights depend on models and judgement, and can be gamed or wrong, as they were for highly rated securitisations and sovereign debt before the crisis. The <strong>leverage ratio</strong> is a simple backstop: Tier 1 capital over total exposure, with no risk weights. The Basel minimum is 3%, with extra for the largest banks. It binds on banks with low-risk-weighted balance sheets (such as mortgage lenders), and is intended to catch what the risk-weighted measure misses.</p>
<h2 id="stress">Stress testing and the supervisory review</h2>
<p>Pillar 2 adds bank-specific requirements: the supervisor can require more capital where its own assessment finds risks not covered by Pillar 1 (concentration, interest-rate risk in the banking book, governance). Regulators also run <strong>supervisory stress tests</strong>, in which banks project capital under severe scenarios.</p>
''' + EX('A credit shock hits capital','Suppose losses of 24 arise on the corporate loan book (6% of the loans) and are charged to equity. Assume RWA falls by the loans written off. What is the CET1 ratio afterwards?',
r'''<p>CET1 falls from 50 to \(50-24=26\). RWA falls from @RWA@ to \(@RWA@-24=@RA@\). The ratio is \(26/@RA@=\) <strong>@RAFT@%</strong>.</p>
<p>That is below the 7.0% needed to avoid restrictions on distributions, and close to the 4.5% minimum. A loss of 6% of one loan book removed almost half of the bank's CET1 ratio, because capital is only about 9% of RWA.''','CET1 falls from @RC@% to @RAFT@%: the buffers are used and distributions are restricted') + r'''
<h2 id="resolution">Beyond capital: resolution</h2>
<p>Capital reduces the chance of failure but cannot prevent it. After the crisis, authorities built <strong>resolution regimes</strong> that allow a failing bank to be restructured without taxpayer support. Key tools are the <strong>bail-in</strong> of creditors, the transfer of critical functions to a bridge bank, and requirements for banks to hold <strong>loss-absorbing debt</strong> (TLAC and MREL) on top of capital. Recovery and resolution plans ("living wills") are required of the largest institutions.</p>
''' + CO('Limits','Capital ratios are only as reliable as the risk weights and the accounting behind them. They are a floor on loss absorption, not a measure of safety. Compare them with the leverage ratio and with stress-test results, not on their own.','warn')
body=fill(body,{'ROWS':rows,'TOT':f'{tot}','RWA':f'{rwa:.0f}','RC':f'{r_cet1:.1f}','RT':f'{r_t1:.1f}','RTC':f'{r_tc:.1f}','REQ':f'{req_cet/100*rwa:.1f}','SUR':f'{surplus:.1f}','LEV':f'{lev:.1f}','RA':f'{rwa_after:.0f}','RAFT':f'{r_after:.1f}'})
body+=CHARTLIB+BARJS('ch-cap',['CET1 min','Tier 1 min','Total min','CET1 + buffer','Total + buffer'],[4.5,6,8,7,10.5],"v.toFixed(1)+'%'",colors=['#118A5E','#118A5E','#118A5E','#C28A2C','#C28A2C'])
lesson('risk-management','06','rk-06-capital-regulation','Capital Adequacy and Regulation',
 'Capital and risk-weighted assets, the Basel I, II and III accords, the capital stack and buffers, the leverage ratio, stress testing and resolution.',
 'How regulation makes banks hold capital against risk: RWA, the evolution of the Basel framework, buffers and the leverage ratio, with a worked capital calculation and stress.',
 'Capital is what stands between a bad quarter and a failure.',
 [('why','Why capital'),('basel','Basel I, II and III'),('stack','The capital stack'),('rwa','Computing RWA'),('leverage','The leverage ratio'),('stress','Stress testing'),('resolution','Resolution')],
 ['Explain why banks are required to hold capital against risk-weighted assets.','Describe the evolution from Basel I to Basel III.','Define CET1, Tier 1, Tier 2 and the regulatory buffers.','Compute risk-weighted assets and capital ratios, and test the effect of losses.','Explain the role of the leverage ratio, stress tests and resolution.'],
 body,
 ['Capital requirements are set against <strong>risk-weighted assets</strong>.','Basel III raised <strong>quality and quantity</strong> of capital and added buffers, a leverage ratio and liquidity standards.','<strong>Buffers</strong> are meant to be used in a downturn, with restrictions on distributions as the penalty.','The <strong>leverage ratio</strong> backstops flawed risk weights.','<strong>Stress tests and resolution regimes</strong> complement capital.'],
 [('Basel III minimum CET1 ratio (before buffers) is…',['2%','4.5%','8%','10.5%'],1,'CET1 minimum 4.5%, Tier 1 6%, total capital 8%.'),
  ('A bank has assets of 1,000 at a 50% average risk weight and CET1 of 40. Its CET1 ratio is…',['4%','8%','10%','50%'],1,'RWA = 500, so 40/500 = 8%.'),
  ('The leverage ratio is intended to…',['Replace risk weighting','Backstop flawed risk weights with a simple unweighted measure','Raise liquidity','Measure credit risk'],1,'It limits balance-sheet leverage independent of model-based weights.')],
 ('/courses/rk-05-liquidity.html','Liability and Liquidity Management'),('/courses/rk-07-off-balance-sheet.html','Off-Balance-Sheet Risk'))
print(rwa,r_cet1,surplus,lev,r_after)
