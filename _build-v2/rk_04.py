from lessonkit import *
import numpy as np
from scipy.stats import norm,t,binom
pos=10_000_000;s=.012
z99=norm.ppf(.99);var1=z99*s*pos;var10=var1*np.sqrt(10)
es99=s*norm.pdf(z99)/.01*pos
z975=norm.ppf(.975);es975=s*norm.pdf(z975)/.025*pos
rng=np.random.default_rng(2);df=4
r=rng.standard_t(df,200000)*s/np.sqrt(df/(df-2))
hv=-np.percentile(r,1)*pos;hes=-r[r<=np.percentile(r,1)].mean()*pos
n=250;p=.01;exp_=n*p
p_ge5=1-binom.cdf(4,n,p);p_ge10=1-binom.cdf(9,n,p);p_le4=binom.cdf(4,n,p)
ks=list(range(0,10));pk=[binom.pmf(k,n,p)*100 for k in ks]
# model with true p=2.5%: chance of landing in red/yellow
p_yel=1-binom.cdf(4,n,.025)
body=r'''
<h2 id="tb">The trading book</h2>
<p><strong>Market risk</strong> is the risk of loss on positions in traded instruments (equities, bonds, currencies, commodities, derivatives) from changes in market prices. It applies to the <strong>trading book</strong>: positions held with the intent to trade, marked to market daily. This differs from the banking book, where loans are held to maturity and interest-rate exposure is managed as in Lesson 3. The distinction matters, because it determines which regulatory capital rules apply.</p>
<p>The portfolio-management course covers value at risk by method in detail. Here the focus is on how banks use it and what regulators do with it.</p>
<h2 id="var">Value at risk</h2>
<p><strong>Value at risk (VaR)</strong> at confidence \(c\) over horizon \(h\) is the loss that is not expected to be exceeded with probability \(c\). For a normal return distribution with daily volatility \(\sigma\):</p>
''' + F('Parametric VaR',r'VaR_{c,\,h}=z_c\;\sigma\sqrt{h}\;V','where \(V\) is the portfolio value and \(z_{99\%}=2.326\). Scaling by \(\sqrt h\) assumes returns are uncorrelated through time.') + EX('Trading desk VaR','A desk holds 10m of positions with daily volatility of 1.2%. Find the 1-day and 10-day 99% VaR and expected shortfall under normality.',
r'''<p>1-day VaR \(=2.326\times1.2\%\times10\text{m}=\) <strong>@V1@</strong>. 10-day VaR \(=@V1@\times\sqrt{10}=\) <strong>@V10@</strong>.</p>
<p>Expected shortfall (the average loss beyond VaR) for a normal distribution is \(\sigma\,\phi(z)/(1-c)=2.665\sigma\), so <strong>@ES@</strong>, about @ESR@% above VaR.''','99% 1-day VaR of @V1@, 10-day VaR of @V10@') + r'''
<p>VaR has two well-known flaws. It says nothing about the size of loss <em>beyond</em> the threshold, and it is not <strong>subadditive</strong>: the VaR of a combined portfolio can exceed the sum of the parts, so it can penalise diversification. And estimates are only as good as the distribution assumed.</p>
<h2 id="es">Expected shortfall and fat tails</h2>
<p><strong>Expected shortfall (ES)</strong>, also called conditional VaR, is the average loss in the worst \(1-c\) of outcomes. It is subadditive, and sensitive to the shape of the tail. With fat-tailed returns (Student-\(t\) with 4 degrees of freedom, scaled to the same 1.2% volatility), simulated 99% VaR is @HV@ and ES is <strong>@HES@</strong>, a ratio of @HR@. Under normality the ratio is only @NR@. Where tails are fat, ES exposes risk that VaR hides, and the gap grows as the confidence level rises.</p>
<p>Under the Basel <strong>Fundamental Review of the Trading Book (FRTB)</strong> the regulatory measure moves from 99% VaR to <strong>97.5% expected shortfall</strong>. For a normal distribution the two are almost equal: 97.5% ES is @ES975@ for this desk against @V1@ for VaR, which is the design aim. For fat-tailed portfolios the ES requirement is higher. FRTB also introduces <strong>liquidity horizons</strong> of 10 to 120 days by risk factor, since positions in illiquid markets cannot be closed in a day.</p>
<h2 id="back">Backtesting</h2>
<p>A VaR model makes a testable claim: a 99% one-day VaR should be exceeded on about 1% of days. Banks compare predicted VaR to actual daily profit and loss and count <strong>exceptions</strong>. Over 250 trading days the expected number is @EXP@. The count follows a binomial distribution if the model is right and exceptions are independent.</p>
''' + CHART('ch-bt','Chance of k exceptions in 250 days if the model is correct','Binomial, probability 1% per day. Per cent.') + r'''
<p>The Basel <strong>traffic-light</strong> approach classifies results: 0 to 4 exceptions is <strong>green</strong>, 5 to 9 <strong>yellow</strong> and 10 or more <strong>red</strong>, with the capital multiplier on VaR rising from the minimum of 3 through the yellow zone. If the model is correct, the chance of five or more exceptions is still @PG5@%, which is why the yellow zone is not an automatic failure, and the chance of ten or more is only @PG10@%. But a model that really has a 2.5% exception rate (underestimating risk by a wide margin) still lands in the green zone with probability @PGREEN@%, so backtesting has limited power, and a clean record does not prove the model is good.</p>
<h2 id="stress">Beyond VaR: stress testing</h2>
<p>VaR describes ordinary conditions. It cannot capture a regime that has no precedent in the data. <strong>Stress testing</strong> asks what happens in specified extreme scenarios: historical (the 2008 crisis, the 2020 market fall), hypothetical (a 300 bp rate shock with equities down 30%), and <strong>reverse stress tests</strong> that work back from an outcome, such as capital falling below the minimum, to find which scenarios would cause it. Limits on VaR are complemented with limits on sensitivities (the Greeks), concentration and stress loss.</p>
'''
body=fill(body,{'V1':f'{var1:,.0f}','V10':f'{var10:,.0f}','ES':f'{es99:,.0f}','ESR':f'{(es99/var1-1)*100:.0f}','HV':f'{hv:,.0f}','HES':f'{hes:,.0f}','HR':f'{hes/hv:.2f}','NR':f'{es99/var1:.2f}','ES975':f'{es975:,.0f}','EXP':f'{exp_:.1f}','PG5':f'{p_ge5*100:.1f}','PG10':f'{p_ge10*100:.2f}','PGREEN':f'{(1-p_yel)*100:.0f}'})
body+=CHARTLIB+BARJS('ch-bt',[str(k) for k in ks],pk,"v.toFixed(1)+'%'",colors=['#118A5E']*5+['#C28A2C']*5,name='Probability')
lesson('risk-management','04','rk-04-market-risk','Market Risk',
 'Trading-book market risk, value at risk, expected shortfall, fat tails, FRTB, backtesting with the traffic-light approach, and stress testing.',
 'How banks measure and control the risk of trading losses: VaR and expected shortfall, what fat tails do to both, how regulators test and use the models, and why stress tests are needed.',
 'VaR tells you how bad a normal bad day is. It does not tell you how bad the worst day is.',
 [('tb','The trading book'),('var','Value at risk'),('es','Expected shortfall'),('back','Backtesting'),('stress','Stress testing')],
 ['Distinguish the trading book from the banking book.','Compute parametric VaR and ES and scale them over horizons.','Explain the weaknesses of VaR and the move to expected shortfall under FRTB.','Backtest a VaR model and interpret the Basel traffic-light zones.','Describe stress and reverse stress testing.'],
 body,
 ['<strong>VaR</strong> is a threshold; <strong>ES</strong> is the average beyond it, and is subadditive.','With <strong>fat tails</strong>, ES is much larger than VaR. Under normality the ratio is about 1.15.','<strong>FRTB</strong> uses 97.5% ES and liquidity horizons.','<strong>Backtests</strong> count exceptions, but have low power to detect a bad model.','<strong>Stress tests</strong> cover what history and VaR do not.'],
 [('Daily VaR is 1m at 99%. 10-day VaR under the square-root rule is about…',['3.2m','10m','1m','5m'],0,'\\(1\\times\\sqrt{10}=3.16\\).'),
  ('Why is expected shortfall preferred to VaR in FRTB?',['It is easier to compute','It measures loss beyond the threshold and is subadditive','It ignores tails','It needs no data'],1,'ES captures tail severity and respects diversification.'),
  ('A model with a 99% VaR records 3 exceptions in 250 days. This is in the…',['Green zone','Yellow zone','Red zone','Not covered'],0,'0 to 4 exceptions is green.')],
 ('/courses/rk-03-interest-rate-risk.html','Interest Rate Risk'),('/courses/rk-05-liquidity.html','Liability and Liquidity Management'))
print(var1,es99,hv,hes,p_ge5,p_ge10,1-p_yel)
