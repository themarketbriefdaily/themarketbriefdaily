from lessonkit import *
import numpy as np
from scipy.stats import norm
def merton(V,D,s,r,T):
    d1=(np.log(V/D)+(r+s*s/2)*T)/(s*np.sqrt(T));d2=d1-s*np.sqrt(T);pd=norm.cdf(-d2)
    E=V*norm.cdf(d1)-D*np.exp(-r*T)*norm.cdf(d2);Dv=V-E
    return d2,pd,E,Dv
V,D,s,r,T=100,70,.25,.03,1
d2,pd,E,Dv=merton(V,D,s,r,T);dd=(np.log(V/D)+(r-s*s/2)*T)/(s*np.sqrt(T))
yld=-np.log(Dv/D)/T;spread=(yld-r)*1e4
vols=[.10,.15,.20,.25,.30,.40];pds=[merton(V,D,v,r,T)[1]*100 for v in vols]
PD,LGD,EAD=.02,.45,10_000_000;EL=PD*LGD*EAD
# portfolio UL: 100 loans, each EAD 1, PD2%, LGD45, corr rho
n=100;rho=.1
sd1=np.sqrt(PD*(1-PD))*LGD  # per-loan sd (LGD fixed)
ul_ind=sd1*np.sqrt(n)  # independent
ul_corr=sd1*np.sqrt(n+n*(n-1)*rho)
body=r'''
<h2 id="def">What credit risk is</h2>
<p><strong>Credit risk</strong> is the risk that a borrower or counterparty fails to meet its obligations in full and on time. For most banks it is the largest risk, typically the biggest share of required capital. It takes two forms: <strong>default risk</strong>, the loss if the borrower fails, and <strong>migration (downgrade) risk</strong>, the fall in the value of an asset as the borrower's credit quality deteriorates, even without default.</p>
<h2 id="el">Expected and unexpected loss</h2>
<p>Credit losses have three building blocks, each estimated separately:</p>
<ul>
<li><strong>Probability of default (PD):</strong> the chance the borrower defaults over a horizon, usually a year.</li>
<li><strong>Loss given default (LGD):</strong> the share of exposure lost if default occurs, after recoveries from collateral and the estate.</li>
<li><strong>Exposure at default (EAD):</strong> the amount outstanding at the time of default, which for credit lines includes expected further drawings.</li>
</ul>
''' + F('Expected loss',r'EL=PD\times LGD\times EAD','Expected loss is a cost of doing business and is priced into loan margins and covered by provisions. The risk is the <em>variation</em> around it.') + EX('Expected loss on a loan','A bank lends 10 million to a firm with a one-year default probability of 2%. In default it expects to recover 55% through collateral. What is the expected loss?',
r'''<p>LGD is \(1-55\%=45\%\). \(EL=0.02\times0.45\times10{,}000{,}000=\) <strong>@EL@</strong>. That is 0.9% of the loan, so the loan must carry a margin of at least 0.9% a year, before funding costs and operating costs, just to break even on credit.''','Expected loss of @EL@, or 0.9% of exposure') + r'''
<p><strong>Unexpected loss (UL)</strong> is the standard deviation of credit losses around EL. Capital is held against it (and beyond, at a chosen confidence level). Unexpected loss on a portfolio depends heavily on correlation between defaults: defaults cluster in recessions. In a portfolio of 100 identical loans of 1 each with PD 2% and LGD 45%, the standard deviation of total losses is @ULI@ if defaults were independent, but @ULC@ if the default correlation is 10%. Correlation multiplies the risk by about @MUL@ times, and it is why concentration (by name, industry or region) is the central problem of credit portfolio management.</p>
<h2 id="merton">The Merton structural model</h2>
<p>Merton (1974) saw that a firm's equity is a call option on its assets, struck at the face value of debt. The firm defaults if, at maturity, asset value \(V_T\) is below the debt \(D\). With asset value following a lognormal process, the default probability is</p>
''' + F('Merton default probability',r'PD=N(-d_2),\qquad d_2=\frac{\ln(V/D)+(\mu-\tfrac12\sigma_V^2)T}{\sigma_V\sqrt T}','\(d_2\) is the <strong>distance to default</strong>: the number of standard deviations the asset value is above the default point. Moody\'s KMV and similar models are built on this idea.') + EX('Default probability from asset value','A firm has assets of 100 with volatility 25%, one-year zero-coupon debt of face value 70, and a risk-free rate of 3%. Under the risk-neutral measure, find the default probability, debt value, and credit spread.',
r'''<p>\(d_2=\big[\ln(100/70)+(0.03-0.5\times0.25^2)\big]/0.25=@D2@\). The risk-neutral default probability is \(N(-d_2)=\) <strong>@PD@%</strong>.</p>
<p>Equity (the call) is worth @E@, so debt is worth \(100-@E@=@DV@\). The yield is \(-\ln(@DV@/70)=@Y@\%\), a <strong>spread of @SP@ basis points</strong> over the risk-free rate.''','Default probability @PD@% and spread of @SP@ bp, driven by asset volatility') + CHART('ch-mer','One-year default probability against asset volatility','Merton model, assets 100, debt 70, risk-free 3%. Risk-neutral probability.') + r'''
<p>The model captures what matters: default risk rises with leverage and with asset volatility. It also explains why equity holders like volatility (their option gains value) while lenders do not. Its limits are the assumptions of a single debt maturity and observable asset value. Extensions allow default before maturity and stochastic rates.</p>
<h2 id="score">Scoring and ratings</h2>
<p>For smaller borrowers with no traded securities, banks use <strong>credit scoring</strong>, statistical models of default on firm characteristics. Altman's Z-score is the classic multivariate discriminant model, combining working capital, retained earnings, EBIT, market value of equity and sales, each scaled by total assets or liabilities. Modern models use logistic regression (as in Lesson 5 of Quantitative Research Methods) and machine learning. Judgement matters at every stage: scores summarise past data, ratings agencies add qualitative assessment, and both lag events. Under the Basel internal ratings-based (IRB) approach, banks with approved models estimate PD, LGD and EAD themselves and use them to compute capital.</p>
<h2 id="spread">What spreads say about default</h2>
<p>Bond and CDS spreads contain compensation for default and for risk. A rough rule is that the spread is the annual default probability times the loss given default: \(s\approx PD\times LGD\). A 1.5% spread with LGD of 60% gives an implied PD of 2.5%. Observed spreads are usually <em>higher</em> than losses justify, because investors demand a premium for bearing default risk, and for illiquidity. So market-implied (risk-neutral) default probabilities overstate real-world ones.</p>
<h2 id="mitigate">Managing credit risk</h2>
<ul>
<li><strong>Diversification and limits</strong> by borrower, sector, country and rating.</li>
<li><strong>Collateral and guarantees</strong> reduce LGD, but their value falls in the same downturn in which borrowers fail (wrong-way risk).</li>
<li><strong>Covenants and monitoring</strong> detect deterioration early.</li>
<li><strong>Netting</strong> of derivative exposures with the same counterparty.</li>
<li><strong>Credit derivatives and securitisation</strong> transfer risk, with their own counterparty and incentive problems (Lesson 7).</li>
<li><strong>Risk-based pricing and provisioning.</strong> Under IFRS 9 and similar rules, banks recognise <strong>expected</strong> credit losses, 12-month ECL for performing loans, lifetime ECL once credit risk has increased significantly.</li>
</ul>
'''
body=fill(body,{'EL':f'£{EL:,.0f}','ULI':f'{ul_ind:.2f}','ULC':f'{ul_corr:.2f}','MUL':f'{ul_corr/ul_ind:.1f}','D2':f'{d2:.2f}','PD':f'{pd*100:.1f}','E':f'{E:.1f}','DV':f'{Dv:.1f}','Y':f'{yld*100:.2f}','SP':f'{spread:.0f}'})
body=body.replace('£10','10')
body+=CHARTLIB+BARJS('ch-mer',[f'{int(v*100)}%' for v in vols],pds,"v.toFixed(1)+'%'",name='PD')
lesson('risk-management','02','rk-02-credit-risk','Credit Risk',
 'Expected and unexpected loss, PD, LGD and EAD, the Merton structural model, credit scoring, spreads and the management of credit risk.',
 'How lenders measure and manage the risk that borrowers do not pay: the PD, LGD and EAD framework, the effect of correlation, the Merton model, scoring, and credit mitigation.',
 'Credit losses are small most years and very large in a few. The art is managing the few.',
 [('def','What credit risk is'),('el','Expected and unexpected loss'),('merton','The Merton model'),('score','Scoring and ratings'),('spread','What spreads say'),('mitigate','Managing credit risk')],
 ['Define PD, LGD, EAD and compute expected loss.','Explain the role of correlation in unexpected loss.','Apply the Merton model to find distance to default, default probability and spread.','Describe credit scoring and the IRB approach.','List the principal credit risk mitigants and their limits.'],
 body,
 ['<strong>EL = PD × LGD × EAD</strong>. It is priced and provisioned. Capital covers the unexpected.','<strong>Correlation</strong> drives portfolio risk: concentration matters more than any single loan.','The Merton model links default to <strong>leverage and asset volatility</strong>. Equity is a call option on the firm.','Spreads reflect default <strong>and</strong> a risk premium, so market-implied PDs overstate real-world PDs.','Collateral reduces loss but may be <strong>correlated</strong> with default (wrong-way risk).'],
 [('A loan of 5m, PD 4%, LGD 50%. Expected loss is…',['100,000','200,000','400,000','2,000,000'],0,'0.04 × 0.50 × 5,000,000 = 100,000.'),
  ('In the Merton model, what happens to default probability if asset volatility rises?',['It falls','It rises','It is unchanged','It becomes zero'],1,'More volatility raises the chance assets end below the debt.'),
  ('Market-implied default probabilities are typically higher than historical ones because…',['Spreads include a risk premium','Banks overestimate losses','Recoveries are zero','Rating agencies are wrong'],0,'Spreads compensate for bearing default risk and illiquidity, not only expected loss.')],
 ('/courses/rk-01-introduction.html','Introduction to FI Risk Management'),('/courses/rk-03-interest-rate-risk.html','Interest Rate Risk'))
print(pd,spread,ul_ind,ul_corr)
