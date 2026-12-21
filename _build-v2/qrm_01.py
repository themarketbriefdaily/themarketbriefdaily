from lessonkit import *
import numpy as np
from scipy import stats
x=np.array([1.2,-0.8,2.1,0.4,-1.5,0.9,3.0,-2.2,0.6,1.1])
n=len(x);m=x.mean();v=x.var(ddof=1);sd=np.sqrt(v)
sk=stats.skew(x,bias=False);ku=stats.kurtosis(x,bias=False)  # excess
def tail(df): s=np.sqrt(df/(df-2)); return stats.t.cdf(-3*1,df,scale=1/s)*0+stats.t.cdf(-3*s,df)
pn=stats.norm.cdf(-3)*100; p4=stats.t.cdf(-3*np.sqrt(4/2),4)*100; p6=stats.t.cdf(-3*np.sqrt(6/4),6)*100
rows=''.join(f'<tr><td>{i+1}</td><td>{a:.1f}</td><td>{a-m:.2f}</td><td>{(a-m)**2:.2f}</td></tr>' for i,a in enumerate(x))
body=r'''
<h2 id="data">Types of data and why it matters</h2>
<p>Quantitative research begins with a plain question: <em>what kind of numbers do I have?</em> The answer decides which tools are valid. A mean of a categorical variable is meaningless; a regression on a cross-section needs different care from one on a time series.</p>
<ul>
<li><strong>Cross-sectional data</strong> observes many units at one time, such as the valuations of 500 firms on one date.</li>
<li><strong>Time-series data</strong> observes one unit over many periods, such as monthly returns on one index. Observations are ordered, usually dependent, and the order carries information.</li>
<li><strong>Panel data</strong> combines both: many firms over many years. It allows controlling for unobserved differences between firms.</li>
<li><strong>Measurement scales.</strong> Nominal (sector), ordinal (a credit rating), interval and ratio (prices, returns). Only ratio and interval scales support averaging in the usual way.</li>
</ul>
<h2 id="returns">Returns: simple and logarithmic</h2>
<p>Finance works with returns, not prices, because returns are comparable across assets and closer to stationary. Two definitions are standard:</p>
''' + F('Simple and log returns',r'R_t=\frac{P_t-P_{t-1}}{P_{t-1}},\qquad r_t=\ln\frac{P_t}{P_{t-1}}=\ln(1+R_t)','Simple returns aggregate across assets (a portfolio return is the weighted sum of asset returns). Log returns aggregate across time (a multi-period return is the sum of period log returns).') + EX('A return that does not average','A stock rises 50% in one year and falls 50% the next. What are the arithmetic average return, the compound result and the sum of log returns?',
r'''<p>The arithmetic average of +50% and -50% is <strong>0%</strong>. But 100 becomes 150 and then 75, a true two-year return of <strong>-25%</strong>. The log returns are \(\ln1.5=0.405\) and \(\ln0.5=-0.693\), summing to <strong>-0.288</strong>, and \(e^{-0.288}-1=-25\%\).</p>''','Averaging simple returns overstates growth. Use the geometric mean or log returns for compounding')+r'''
<h2 id="describe">Describing a distribution</h2>
<p>Four numbers summarise most of what you need about a return series: location, spread, asymmetry and tail weight.</p>
''' + F('Sample moments',r'\bar{x}=\frac1n\sum x_i,\quad s^2=\frac1{n-1}\sum(x_i-\bar x)^2,\quad \text{Skew}=\frac1n\sum\Big(\frac{x_i-\bar x}{s}\Big)^3,\quad \text{Kurt}=\frac1n\sum\Big(\frac{x_i-\bar x}{s}\Big)^4','Excess kurtosis is kurtosis minus 3, which is the value for a normal distribution. The sample variance divides by \(n-1\) so that it is an unbiased estimate.') + EX('Compute the moments for ten monthly returns','Monthly returns in per cent: 1.2, -0.8, 2.1, 0.4, -1.5, 0.9, 3.0, -2.2, 0.6, 1.1.',
r'''<p>Mean: \(\bar x=@M@\%\). Sum of squared deviations \(=@SS@\), so \(s^2=@SS@/9=@V@\) and the standard deviation is <strong>@SD@%</strong> a month.</p>
<p>Skewness (bias-corrected) is @SK@ and excess kurtosis is @KU@. With ten observations these are very imprecise: the standard error of sample skewness is roughly \(\sqrt{6/n}=0.77\), so neither value is distinguishable from the normal distribution's 0.''','Mean @M@%, standard deviation @SD@% a month, annualised volatility about @AV@%')+r'''
<div class="scroll"><table><thead><tr><th>Month</th><th>Return (%)</th><th>Deviation</th><th>Squared</th></tr></thead><tbody>@ROWS@</tbody></table></div>
<p>To annualise monthly volatility, multiply by \(\sqrt{12}\), which assumes returns are uncorrelated through time. Here that gives @SD@% × 3.46 = @AV@%.</p>
<h2 id="fat">The normal distribution and fat tails</h2>
<p>The normal distribution is the default model because it is fully described by its mean and variance, and because sums of many small effects tend toward it (the central limit theorem, Lesson 2). But financial returns have <strong>fat tails</strong>: extreme moves happen far more often than a normal distribution implies. A common alternative is the Student-\(t\) distribution, whose degrees of freedom control the tail weight.</p>
<p>Compare the probability of a fall of three standard deviations or more, when each distribution is scaled to the same standard deviation:</p>
<div class="chart"><h3>Chance of a 3-sigma daily loss (per cent of days)</h3><div class="csub">Normal against Student-t with 6 and 4 degrees of freedom, all with the same variance.</div><div id="ch-tail"></div></div>
<p>The normal gives @PN@% of days, or about one day in @DN@. The t with 4 degrees of freedom gives @P4@%, about @R4@ times as often. This is why risk models that assume normality understate the frequency of crises, a point Lesson 4 of the Portfolio Management course returns to under value at risk.</p>
<h2 id="correlation">Correlation is not causation</h2>
<p>The correlation between two variables, \(\rho=\mathrm{Cov}(X,Y)/(\sigma_X\sigma_Y)\), measures linear association on a scale from -1 to 1. It is symmetric, sensitive to outliers, and blind to non-linear relationships. It does not say that one variable causes the other. Three situations produce strong correlations with no causal link: a common driver (ice cream sales and drownings both rise in summer), reverse causation, and chance, especially when many relationships are searched. Regression (Lessons 3 and 4) and careful design are the tools for going beyond association.</p>
''' + CO('Rule of thumb','Plot the data before computing anything. A scatter plot or histogram shows outliers, clusters, non-linearity and data errors that no summary statistic reveals.','warn')
for k,val in {'M':f'{m:.2f}','SS':f'{((x-m)**2).sum():.2f}','V':f'{v:.2f}','SD':f'{sd:.2f}','SK':f'{sk:.2f}','KU':f'{ku:.2f}','AV':f'{sd*np.sqrt(12):.1f}','ROWS':rows,'PN':f'{pn:.2f}','DN':f'{100/pn:,.0f}','P4':f'{p4:.2f}','R4':f'{p4/pn:.0f}'}.items(): body=body.replace('@'+k+'@',val)
body+='''<script src="/assets/mbd-charts.js?v=2"></script><script>MBD.bar(document.getElementById('ch-tail'),{labels:['Normal','Student-t, 6 df','Student-t, 4 df'],series:[{name:'Probability',color:'#118A5E',colors:['#118A5E','#C28A2C','#0E3B30'],values:[%.3f,%.3f,%.3f]}],fmt:function(v){return v.toFixed(2)+'%%'},valueLabels:true});</script>'''%(pn,p6,p4)
lesson('quantitative-research-methods','01','qrm-01-foundations','Foundations of Quantitative Methods',
 'Data types, simple and log returns, sample moments, the normal distribution and fat tails, and the difference between correlation and causation.',
 'The vocabulary and tools that everything else rests on: types of data, returns, the four moments of a distribution, why normal assumptions fail in the tails, and what correlation can and cannot tell you.',
 'Before any model, know what kind of data you have and what it looks like.',
 [('data','Types of data'),('returns','Returns'),('describe','Describing a distribution'),('fat','Fat tails'),('correlation','Correlation and causation')],
 ['Distinguish cross-sectional, time-series and panel data and the measurement scales.','Compute and compare simple and log returns, and explain why averaging simple returns misleads.','Calculate the sample mean, variance, skewness and kurtosis.','Explain why financial returns have fat tails and the consequence for risk.','State what correlation does not show.'],
 body,
 ['Match the tool to the <strong>type of data</strong>.','Use <strong>log returns to compound across time</strong> and simple returns across assets. Do not average simple returns to measure growth.','Summarise a distribution with <strong>mean, variance, skewness and kurtosis</strong>, and mind the sampling error of the higher moments.','Real returns have <strong>fat tails</strong>. Normal models understate extreme losses.','<strong>Correlation is association</strong>, not cause.'],
 [('A stock rises 20% then falls 20%. Its two-year return is…',['0%','-4%','+4%','-2%'],1,'\\(1.2\\times0.8=0.96\\), a loss of 4%, even though the arithmetic average is 0%.'),
  ('Monthly volatility of 4% annualises (assuming uncorrelated returns) to about…',['16%','13.9%','48%','8%'],1,'\\(4\\%\\times\\sqrt{12}=13.9\\%\\).'),
  ('Excess kurtosis above zero means…',['Returns are skewed to the right','Tails are heavier than a normal distribution','Volatility is high','The mean is not defined'],1,'Positive excess kurtosis indicates fatter tails and a higher chance of extreme observations than the normal distribution.'),
  ('Two series have a correlation of 0.9. Which conclusion is justified?',['One causes the other','They move together in a linear sense; the cause is unknown','They are the same variable','Regression is unnecessary'],1,'Correlation measures linear association only.')],
 ('/courses/quantitative-research-methods.html','Course overview'),('/courses/qrm-02-inference.html','Inference and Hypothesis Testing'))
print(sk,ku,p4,pn,p6,sd)
