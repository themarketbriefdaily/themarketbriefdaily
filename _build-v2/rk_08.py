from lessonkit import *
import numpy as np
ec=np.array([60.,30.,20.]);names=['Credit','Market','Operational']
C=np.array([[1,.5,.2],[.5,1,.1],[.2,.1,1]])
tot=ec.sum();agg=float(np.sqrt(ec@C@ec));div=(1-agg/tot)*100
corrs=[0,.25,.5,.75,1.0]
aggs=[float(np.sqrt(sum(ec[i]*ec[j]*(1 if i==j else r) for i in range(3) for j in range(3)))) for r in corrs]
units=[('Corporate lending',120,50,20,400),('Trading',90,40,10,250),('Retail mortgages',60,35,5,300)]
hurdle=.12
ra=[(n,(r-c-e)/ecap*100,(r-c-e),ecap) for n,r,c,e,ecap in units]
rows=''.join(f'<tr><td>{n}</td><td>{r}</td><td>{c}</td><td>{e}</td><td>{ecap}</td><td>{x:.1f}%</td></tr>' for (n,r,c,e,ecap),(_,x,_,_) in zip(units,ra))
body=r'''
<h2 id="why">Why integrate</h2>
<p>Lessons 2 to 7 treated risks one at a time. A bank, though, runs them all at once, and they are not independent: a recession raises defaults, lowers asset prices and slows funding markets in the same quarter. <strong>Integrated (enterprise) risk management</strong> brings the risks together so that management can answer three questions: how much total risk are we taking, is it within what we can afford, and are we being paid enough for it?</p>
<h2 id="appetite">Risk appetite and governance</h2>
<p>The foundation is a <strong>risk appetite statement</strong> approved by the board, setting out the amount and type of risk the bank is willing to take to pursue its strategy. It is expressed in measures that can be monitored: minimum capital and liquidity ratios, maximum concentrations, earnings volatility, loss tolerance, and qualitative statements on conduct. It cascades into limits for business lines and desks. Supporting it are:</p>
<ul>
<li><strong>Clear accountability</strong>: the board sets appetite, executives manage within it, a chief risk officer leads an independent function, and internal audit provides assurance (the three lines of defence in Lesson 1).</li>
<li><strong>Risk data aggregation and reporting.</strong> The Basel Committee's principles (BCBS 239) require banks to be able to produce accurate risk data quickly across the group, including in stress.</li>
<li><strong>Risk culture</strong>: incentives, tone from the top and willingness to escalate bad news. Remuneration schemes that reward short-term revenue without regard to risk encourage the behaviour risk management exists to prevent.</li>
</ul>
<h2 id="aggregate">Aggregating risk and the value of diversification</h2>
<p>Each risk type has its own capital measure. The simplest aggregation adds them up, which assumes every risk hits at the worst time together. Using correlations between them gives a lower, more realistic figure. For standalone economic capital \(EC_i\) and correlations \(\rho_{ij}\):</p>
''' + F('Aggregated economic capital',r'EC_{total}=\sqrt{\sum_i\sum_j\rho_{ij}\,EC_i\,EC_j}','With all correlations equal to 1, total capital equals the simple sum. With less than perfect correlation there is a diversification benefit.') + EX('Diversification across risk types','Standalone economic capital is 60 for credit, 30 for market and 20 for operational risk. Correlations are 0.5 (credit, market), 0.2 (credit, operational) and 0.1 (market, operational). Find total economic capital and the diversification benefit.',
r'''<p>The simple sum is \(60+30+20=@TOT@\). Using the correlations, total capital is <strong>@AGG@</strong>. The diversification benefit is \(@TOT@-@AGG@=@BEN@\), or <strong>@DIV@%</strong> of the sum.''','Aggregated capital of @AGG@, a @DIV@% diversification benefit') + CHART('ch-ag','Total economic capital against assumed correlation','Standalone capital 60, 30 and 20; the same correlation assumed between each pair.') + r'''
<p>The figure is only as reliable as the correlations, which are the hardest inputs to estimate and rise in crises, when diversification is needed most. For this reason, regulators generally require <strong>conservative</strong> aggregation (simple addition) of regulatory capital across risk types, while banks use diversified economic capital for internal decisions. Methods include variance-covariance as above, simulation, and <strong>copulas</strong> for non-linear dependence between risks.</p>
<h2 id="raroc">Risk-adjusted performance</h2>
<p>If capital is scarce, businesses should be judged on return relative to the capital they use, not on profit alone. The standard measure is <strong>RAROC</strong>, risk-adjusted return on capital:</p>
''' + F('RAROC',r'RAROC=\frac{\text{Revenue}-\text{Costs}-\text{Expected loss}}{\text{Economic capital}}','Compare with the hurdle rate, the cost of equity. A business with RAROC above the hurdle creates value; below it destroys value, however large its profit.') + EX('Which business earns its capital?','Compare three business lines against a 12% cost of equity.',
r'''<div class="scroll"><table><thead><tr><th>Business</th><th>Revenue</th><th>Costs</th><th>Expected loss</th><th>Economic capital</th><th>RAROC</th></tr></thead><tbody>@ROWS@</tbody></table></div>
<p>Trading is the best performer on this measure (@R2@%), corporate lending is just above the hurdle (@R1@%) and mortgages fall short (@R3@%), even though mortgages show a positive profit of 20. Capital should flow, over time, toward businesses with RAROC above the hurdle, and prices, limits or exits adjusted for the others.''','Only two of three businesses exceed the 12% hurdle') + r'''
<h2 id="stress">Integrated stress testing</h2>
<p>A single macroeconomic scenario (a deep recession, a rate shock, a property-price fall) can be run through <em>all</em> the risk models at once: credit losses rise, trading and securities losses occur, net interest income changes, funding costs increase, and the effect on capital and liquidity is traced. This avoids the false comfort of risk-by-risk stress testing. The Bank of England, the ECB and the US Federal Reserve run industry-wide exercises. <strong>Reverse stress testing</strong> starts instead from failure and asks what would cause it.</p>
<h2 id="model">Model and operational risk</h2>
<p>Integration also means managing the risk in the models themselves. <strong>Model risk</strong> is the risk of loss from errors in models or their use. Good practice includes independent validation, documentation of assumptions and limits, performance monitoring, and a model inventory. <strong>Operational risk</strong> covers losses from failed processes, people, systems and external events: Basel defines seven loss-event categories, from internal and external fraud to execution errors and business disruption. Its capital requirement under Basel III uses a standardised approach based on business volume and the bank's own loss history.</p>
''' + CO('Principle','Integration is not a bigger model. It is a set of decisions: how much risk to take, who is accountable, how capital is allocated, and what happens when limits are breached. The measurement exists to make those decisions better.','warn')
body=fill(body,{'TOT':f'{tot:.0f}','AGG':f'{agg:.1f}','BEN':f'{tot-agg:.1f}','DIV':f'{div:.0f}','ROWS':rows,'R1':f'{ra[0][1]:.1f}','R2':f'{ra[1][1]:.1f}','R3':f'{ra[2][1]:.1f}'})
body+=CHARTLIB+BARJS('ch-ag',['0','0.25','0.5','0.75','1.0'],aggs,"v.toFixed(0)",colors=['#118A5E','#118A5E','#118A5E','#C28A2C','#0E3B30'],name='Total capital')
lesson('risk-management','08','rk-08-integrated-risk','Integrated Risk Management',
 'Risk appetite and governance, aggregating risks with correlation, economic capital and RAROC, integrated stress testing, and model and operational risk.',
 'How a bank brings credit, market, liquidity and operational risk into one framework: appetite, aggregation and diversification, risk-adjusted performance, and integrated stress tests.',
 'Risks do not arrive one at a time. A framework has to cope with all of them at once.',
 [('why','Why integrate'),('appetite','Risk appetite'),('aggregate','Aggregation'),('raroc','RAROC'),('stress','Integrated stress testing'),('model','Model and operational risk')],
 ['Describe a risk appetite framework and the governance that supports it.','Aggregate risks using correlations and compute the diversification benefit.','Calculate RAROC and compare it with a hurdle rate.','Explain integrated and reverse stress testing.','Describe model risk and operational risk management.'],
 body,
 ['A <strong>risk appetite statement</strong> and clear accountability turn risk measures into decisions.','Aggregation with correlations gives a <strong>diversification benefit</strong>, but correlations rise in a crisis.','<strong>RAROC</strong> measures return on risk capital against a hurdle. Profit alone is the wrong test.','<strong>Integrated stress tests</strong> run one scenario through every risk.','<strong>Model and operational risk</strong> need independent validation and monitoring.'],
 [('RAROC of 9% against a cost of equity of 12% means the business…',['Creates value','Destroys value','Is risk-free','Has no economic capital'],1,'It earns less than the cost of the capital it consumes.'),
  ('Total economic capital is lower than the sum of standalone figures because of…',['Double counting','Imperfect correlation between risks','Regulation','Taxes'],1,'Risks are unlikely to peak together, so diversification reduces the total.'),
  ('A reverse stress test starts from…',['The best scenario','A defined failure outcome, then finds the causes','Last year\'s losses','The risk-free rate'],1,'It works backward from an outcome such as breaching the capital minimum.')],
 ('/courses/rk-07-off-balance-sheet.html','Off-Balance-Sheet Risk'),('/courses/rk-09-climate-technology.html','Climate Risk and Technology Innovation'))
print(agg,div,aggs,[x for _,x,_,_ in ra])
