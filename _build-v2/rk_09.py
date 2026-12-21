from lessonkit import *
import numpy as np
secs=[('Power generation (fossil-heavy)',100,.020,2.5),('Oil and gas',120,.015,2.0),('Heavy industry and materials',150,.018,1.6),('Real estate (low efficiency)',200,.012,1.4),('Services and technology',300,.008,1.05)]
LGD=.45
base=[a*pd*LGD for _,a,pd,_ in secs];stress=[a*pd*m*LGD for _,a,pd,m in secs]
tb=sum(base);ts=sum(stress);tot=sum(a for _,a,_,_ in secs)
rows=''.join(f'<tr><td>{n}</td><td>{a}</td><td>{pd*100:.1f}%</td><td>{pd*m*100:.1f}%</td><td>{b:.2f}</td><td>{s:.2f}</td></tr>' for (n,a,pd,m),b,s in zip(secs,base,stress))
rng=np.random.default_rng(9);lam=3;mu=np.log(.2);sg=1.6;N=100000
cnt=rng.poisson(lam,N);loss=np.array([rng.lognormal(mu,sg,c).sum() if c else 0 for c in cnt])
mean=loss.mean();q99=np.percentile(loss,99);q999=np.percentile(loss,99.9)
body=r'''
<h2 id="climate">Climate-related financial risk</h2>
<p>Climate change is a source of financial risk that is different in kind from those in earlier lessons: it is forward-looking, non-linear, wide-ranging, and unfolds over horizons longer than most risk models cover. Supervisors, including the Prudential Regulation Authority and the Basel Committee, now expect banks to identify and manage it within existing risk frameworks, not treat it as a separate matter. Two channels are distinguished:</p>
<ul>
<li><strong>Physical risk.</strong> The direct effects of a changing climate: <em>acute</em> events (floods, storms, wildfires) and <em>chronic</em> shifts (sea-level rise, heat stress, water scarcity). They damage collateral and reduce borrower income.</li>
<li><strong>Transition risk.</strong> The effects of the move to a low-carbon economy: carbon pricing and regulation, technological change, shifts in demand and investor sentiment. They strand assets and squeeze margins in carbon-intensive sectors.</li>
</ul>
<p>These risks reach a bank through the familiar channels: higher <strong>credit</strong> losses as borrowers weaken and collateral values fall, <strong>market</strong> losses as asset prices reprice, <strong>operational</strong> disruption of premises and suppliers, and <strong>liquidity</strong> and reputational effects. They are therefore drivers of existing risks, rather than a separate risk category.</p>
<h2 id="scenario">Scenario analysis</h2>
<p>Historical data cannot measure climate risk, since the future will not resemble the past. The main tool is <strong>scenario analysis</strong> using paths for emissions, policy, temperature and the economy. The Network for Greening the Financial System (NGFS) publishes reference scenarios, grouped as <strong>orderly</strong> (early and smooth policy action), <strong>disorderly</strong> (late or abrupt action, with larger transition costs), and <strong>hot house world</strong> (little action, severe physical effects). Central banks have run stress tests on them, such as the Bank of England's Climate Biennial Exploratory Scenario (2021).</p>
''' + EX('Transition stress on a loan book','A bank has 870 of corporate and real-estate lending across five sectors, with LGD of 45%. In a disorderly transition scenario, default probabilities are multiplied by the factors below (illustrative figures, not forecasts). Compare expected loss before and after.',
r'''<div class="scroll"><table><thead><tr><th>Sector</th><th>Exposure</th><th>PD now</th><th>PD stressed</th><th>EL now</th><th>EL stressed</th></tr></thead><tbody>@ROWS@<tr><td><strong>Total</strong></td><td><strong>@TOT@</strong></td><td></td><td></td><td><strong>@TB@</strong></td><td><strong>@TS@</strong></td></tr></tbody></table></div>
<p>Expected loss rises from @TB@ to @TS@, an increase of <strong>@UP@%</strong>. Most of the increase (@SHARE@%) comes from three sectors that hold @EXPSH@% of the book. Spreading the shock evenly would hide this: the risk is a <em>concentration</em> in the most transition-exposed sectors.''','Expected loss up @UP@%, concentrated in carbon-intensive sectors') + CHART('ch-cl','Expected loss by sector, now and in a disorderly transition','Illustrative figures.') + r'''
<h2 id="measure">Measurement and disclosure</h2>
<ul>
<li><strong>Financed emissions</strong> are the greenhouse-gas emissions attributable to a bank's lending and investments. The Partnership for Carbon Accounting Financials (PCAF) gives a standard method for attributing them to loans. Data quality is the main limit: many borrowers do not report emissions, so estimates are used.</li>
<li><strong>Disclosure frameworks</strong> have converged on the recommendations of the Task Force on Climate-related Financial Disclosures (TCFD) and, internationally, the ISSB standard IFRS S2: governance, strategy, risk management, metrics and targets.</li>
<li><strong>Risk integration</strong>: climate factors added to credit assessment, pricing, limits and stress tests, with time horizons long enough to matter (often beyond the 3 to 5 year planning window).</li>
</ul>
<h2 id="tech">Technology and operational resilience</h2>
<p>Technology brings opportunity (lower cost, better data, new products) and new risk. Four themes dominate.</p>
<ul>
<li><strong>Cyber and information security.</strong> Ransomware, data theft and denial-of-service attacks threaten the confidentiality, integrity and availability of systems.</li>
<li><strong>Third-party and concentration risk.</strong> Reliance on a few cloud and software providers means one outage or breach can affect many institutions at once.</li>
<li><strong>Model and AI risk.</strong> Machine-learning models can be opaque, biased or fragile when conditions change. They need validation, explainability proportionate to use, and human oversight.</li>
<li><strong>Fintech and new entrants</strong> (payments, digital lending, crypto-assets) shift where risk sits, and sometimes sit outside the perimeter of regulation.</li>
</ul>
<p>Regulation is moving from asking whether a firm can <em>prevent</em> disruption to asking whether it can <em>withstand and recover</em> from it. In the UK, firms must identify their important business services and set <strong>impact tolerances</strong>, the maximum disruption they can accept, and show they can stay within them. The EU's Digital Operational Resilience Act (DORA) applies similar requirements and extends oversight to critical technology providers.</p>
<h3>Measuring cyber and operational loss</h3>
<p>Operational losses are usually modelled with a <strong>loss distribution approach</strong>: a frequency distribution (how many events a year, often Poisson) combined with a severity distribution (how large each is, usually heavy-tailed like the lognormal). Total annual loss is the sum. For a firm with an average of 3 events a year and a lognormal severity of median 0.2m and sigma 1.6, a simulation of 100,000 years gives:</p>
''' + CHART('ch-op','Simulated annual operational loss (millions)','3 events a year on average; lognormal severity, median 0.2m. 100,000 simulated years.') + r'''
<p>The mean annual loss is @MEAN@m, but the 1-in-100 year loss is @Q99@m and the 1-in-1,000 year loss is @Q999@m, many times the average. A firm that provisions for the mean is unprepared for the tail, and the tail is dominated by a few very large events, which is why capital, insurance and business continuity planning matter more than expected-loss budgeting.</p>
''' + CO('Direction','Climate and technology risk are not separate silos. They enter the same credit, market, liquidity and operational frameworks, and the same capital and stress-testing process. The test of a good framework is whether a new risk can be added without rebuilding it.','warn')
body=fill(body,{'ROWS':rows,'TOT':f'{tot}','TB':f'{tb:.1f}','TS':f'{ts:.1f}','UP':f'{(ts/tb-1)*100:.0f}','SHARE':f'{sum(s-b for s,b in list(zip(stress,base))[:3])/(ts-tb)*100:.0f}','EXPSH':f'{sum(a for _,a,_,_ in secs[:3])/tot*100:.0f}','MEAN':f'{mean:.1f}','Q99':f'{q99:.1f}','Q999':f'{q999:.1f}'})
secshort=['Power','Oil & gas','Heavy industry','Real estate','Services']
body+=CHARTLIB+f"<script>MBD.bar(document.getElementById('ch-cl'),{{labels:{secshort},series:[{{name:'Now',color:'#118A5E',values:{[round(b,2) for b in base]}}},{{name:'Disorderly transition',color:'#C28A2C',values:{[round(s,2) for s in stress]}}}],fmt:function(v){{return v.toFixed(1)}}}});</script>"+BARJS('ch-op',['Mean','1-in-100','1-in-1,000'],[mean,q99,q999],"v.toFixed(1)+'m'",colors=['#118A5E','#C28A2C','#0E3B30'])
lesson('risk-management','09','rk-09-climate-technology','Climate Risk and Technology Innovation',
 'Physical and transition climate risk, NGFS scenarios, financed emissions and disclosure, cyber and third-party risk, AI model risk and operational resilience.',
 'Two newer sources of risk: climate change and technology. How supervisors expect banks to measure them, with a transition stress and a loss-distribution simulation.',
 'New risks arrive through old channels. The skill is seeing which ones.',
 [('climate','Climate-related risk'),('scenario','Scenario analysis'),('measure','Measurement and disclosure'),('tech','Technology and resilience')],
 ['Distinguish physical and transition climate risk and their transmission channels.','Explain scenario analysis and NGFS scenarios.','Describe financed emissions and climate disclosure frameworks.','Identify the main technology risks and the resilience regime.','Explain the loss distribution approach to operational loss.'],
 body,
 ['Climate risk is a <strong>driver of credit, market, operational and liquidity risk</strong>, through physical and transition channels.','Because history does not help, banks use <strong>scenario analysis</strong>. Concentration in carbon-intensive sectors is the main exposure.','<strong>Financed emissions and disclosure</strong> rest on poor data, which is improving.','Technology risk includes <strong>cyber, third-party concentration and AI model risk</strong>. Regulation now focuses on <strong>resilience</strong>.','Operational losses are <strong>heavy-tailed</strong>. The mean badly understates the tail.'],
 [('A flood damaging a borrower\'s premises is an example of…',['Transition risk','Acute physical risk','Basis risk','Model risk'],1,'Floods and storms are acute physical risks.'),
  ('In a loss distribution approach, annual loss is built from…',['A frequency distribution and a severity distribution','The mean loss only','Credit ratings','The leverage ratio'],0,'How often losses occur combined with how large each one is.'),
  ('Why is third-party concentration a systemic issue?',['Providers are expensive','One outage or breach at a provider can hit many firms at once','It raises interest rates','It affects only small banks'],1,'Shared reliance creates a common point of failure.')],
 ('/courses/rk-08-integrated-risk.html','Integrated Risk Management'),None)
print(tb,ts,mean,q99,q999)
