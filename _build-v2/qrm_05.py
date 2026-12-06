from lessonkit import *
import numpy as np, statsmodels.api as sm
from sklearn.metrics import roc_auc_score
rng=np.random.default_rng(5);n=800
x=rng.normal(0,1,n)  # standardised leverage
p=1/(1+np.exp(-(-1.6+1.1*x)));yb=(rng.random(n)<p).astype(int)
X=sm.add_constant(x)
lg=sm.Logit(yb,X).fit(disp=0);pb=sm.Probit(yb,X).fit(disp=0);lp=sm.OLS(yb,X).fit()
b0,b1=lg.params;se1=lg.bse[1];odds=np.exp(b1);ph=lg.predict(X);me=(ph*(1-ph)*b1).mean()
pred=(ph>=.5).astype(int);acc=(pred==yb).mean();base=1-yb.mean()
tp=((pred==1)&(yb==1)).sum();fn=((pred==0)&(yb==1)).sum();fp=((pred==1)&(yb==0)).sum();tn=((pred==0)&(yb==0)).sum()
auc=roc_auc_score(yb,ph);mcf=1-lg.llf/lg.llnull
lpfit=lp.predict(X);out=((lpfit<0)|(lpfit>1)).sum()
xs=np.linspace(-3,3,13);lc=[float(round(100/(1+np.exp(-(b0+b1*v))),1)) for v in xs];lpc=[float(round(100*(lp.params[0]+lp.params[1]*v),1)) for v in xs]
body=r'''
<h2 id="why">When the outcome is yes or no</h2>
<p>Many questions in finance have a binary answer: does the firm default, is the bid accepted, does the fund survive, did the market rise. The dependent variable \(y\) takes values 0 or 1, and we want to model the <strong>probability</strong> \(P(y=1\mid x)\).</p>
<h2 id="lpm">The linear probability model</h2>
<p>The simplest approach regresses \(y\) on \(x\) by OLS. The coefficient is then the change in probability per unit of \(x\), which is easy to read. But the model has structural problems: fitted values can fall outside the range 0 to 1, the errors are necessarily heteroskedastic (a binary variable's variance depends on its mean), and a straight line cannot capture the flattening of probabilities near 0 and 1. In the simulated data below (800 firms), the linear model gives @OUT@ fitted probabilities below 0 or above 1.</p>
<h2 id="logit">Logit and probit</h2>
<p>The fix is to pass a linear index through a function that squeezes it into the interval from 0 to 1. The <strong>logit</strong> uses the logistic function and the <strong>probit</strong> the normal cumulative distribution:</p>
''' + F('Logit model',r'P(y=1\mid x)=\frac{1}{1+e^{-(\beta_0+\beta_1x)}},\qquad \ln\frac{p}{1-p}=\beta_0+\beta_1x','The log of the odds, \(p/(1-p)\), is linear in \(x\). Probit replaces the logistic function with \(\Phi(\beta_0+\beta_1x)\). The two give almost identical probabilities; their coefficients differ by a scale factor of about 1.6.') + r'''
<div class="chart"><h3>Default probability against leverage: logit against linear fit</h3><div class="csub">Simulated data, 800 firms. Leverage is standardised.</div><div id="ch-lg"></div></div>
<p>The logit curve flattens toward 0 and 100%, while the straight line from OLS passes below zero at low leverage. This is why the linear model is a rough tool only.</p>
<h2 id="mle">Estimation by maximum likelihood</h2>
<p>Logit and probit have no closed-form solution. They are estimated by <strong>maximum likelihood</strong>: choose the coefficients that make the observed 0s and 1s most probable. The log-likelihood is</p>
''' + F('Log-likelihood',r'\ell(\beta)=\sum_{i}\Big[y_i\ln p_i+(1-y_i)\ln(1-p_i)\Big]','Maximised numerically. Standard errors come from the curvature of \(\ell\). Tests use the z-statistic \(\hat\beta/SE\) and the likelihood ratio test.') + r'''
<h2 id="interp">Interpreting the coefficients</h2>
<p>The raw coefficient is the effect on the <em>log-odds</em>, which no one thinks in. Two transformations help.</p>
<ul>
<li><strong>Odds ratio</strong>, \(e^{\beta}\): the multiplicative change in the odds for a one-unit rise in \(x\).</li>
<li><strong>Marginal effect</strong>, \(\partial p/\partial x=p(1-p)\beta\): the change in <em>probability</em>. It depends on where you are on the curve, so it is reported at the mean or averaged across observations.</li>
</ul>
''' + EX('Read a fitted logit','On the 800 simulated firms the logit gives an intercept of @B0@ and a slope of @B1@ (standard error @SE1@) on standardised leverage. Interpret it.',
r'''<p>The slope is highly significant (\(z=@Z@\)) and the odds ratio is \(e^{@B1@}=\) <strong>@OR@</strong>: each one-standard-deviation rise in leverage multiplies the odds of default by about @OR@. The average marginal effect is <strong>@ME@ percentage points</strong> of default probability per standard deviation. The true values used to generate the data were -1.6 and 1.1.''','Odds ratio @OR@; average marginal effect @ME@ percentage points')+r'''
<h2 id="eval">How good is the model?</h2>
<p>\(R^2\) does not carry over. Use <strong>McFadden's pseudo-\(R^2\)</strong>, \(1-\ell/\ell_0\), where \(\ell_0\) is the log-likelihood of an intercept-only model (here @MCF@), and, more usefully, how well the model <em>classifies</em>.</p>
<div class="scroll"><table><thead><tr><th></th><th>Predicted default</th><th>Predicted no default</th></tr></thead><tbody>
<tr><td>Actual default</td><td>@TP@ (true positives)</td><td>@FN@ (false negatives)</td></tr>
<tr><td>Actual no default</td><td>@FP@ (false positives)</td><td>@TN@ (true negatives)</td></tr></tbody></table></div>
<p>Accuracy at a 0.5 cut-off is @ACC@%. That sounds good until compared with the naive rule of predicting that nobody defaults, which scores @BASE@% because most firms do not default. When classes are imbalanced, accuracy is a poor measure. Look at <strong>recall</strong> (the share of actual defaults caught, @REC@%), <strong>precision</strong> (the share of flagged firms that default, @PRE@%), and the <strong>ROC curve</strong> and its area (AUC), which does not depend on a cut-off. The AUC here is @AUC@, where 0.5 is no skill and 1.0 perfect.</p>
''' + CO('Practice','Choose the cut-off to reflect the cost of each error. Missing a default usually costs far more than a false alarm, so the right threshold is rarely 0.5. And always judge the model out of sample (Lesson 6).','warn')
fmt={'OUT':str(out),'B0':f'{b0:.2f}','B1':f'{b1:.2f}','SE1':f'{se1:.2f}','Z':f'{b1/se1:.1f}','OR':f'{odds:.2f}','ME':f'{me*100:.1f}','MCF':f'{mcf:.2f}','TP':str(tp),'FN':str(fn),'FP':str(fp),'TN':str(tn),'ACC':f'{acc*100:.0f}','BASE':f'{base*100:.0f}','REC':f'{tp/(tp+fn)*100:.0f}','PRE':f'{tp/max(tp+fp,1)*100:.0f}','AUC':f'{auc:.2f}'}
for k,val in fmt.items(): body=body.replace('@'+k+'@',val)
body+='''<script src="/assets/mbd-charts.js?v=2"></script><script>MBD.line(document.getElementById('ch-lg'),{x:%s,series:[{name:'Logit',color:'#118A5E',values:%s},{name:'Linear (OLS)',color:'#C28A2C',values:%s}],fmt:function(v){return v.toFixed(0)+'%%'},xlabel:'Leverage (standard deviations)',xfmt:function(v){return v}});</script>'''%([float(v) for v in xs],lc,lpc)
lesson('quantitative-research-methods','05','qrm-05-binary-choice','Binary Choice Models',
 'The linear probability model, logit and probit, maximum likelihood, odds ratios, marginal effects, and evaluating classification models.',
 'How to model yes-or-no outcomes such as default or survival: why OLS is a poor fit, how logit and probit work, how to read their coefficients, and how to judge a classifier honestly.',
 'When the outcome is a probability, the model has to stay between 0 and 1.',
 [('why','Binary outcomes'),('lpm','The linear probability model'),('logit','Logit and probit'),('mle','Maximum likelihood'),('interp','Interpreting coefficients'),('eval','Evaluating the model')],
 ['Explain the limits of the linear probability model.','Specify logit and probit models and estimate them by maximum likelihood.','Interpret coefficients through odds ratios and marginal effects.','Evaluate a binary model with pseudo-R-squared, the confusion matrix, precision, recall and AUC.'],
 body,
 ['The linear probability model can give <strong>probabilities outside 0 to 1</strong> and has non-constant error variance.','<strong>Logit and probit</strong> pass a linear index through a squashing function and are estimated by <strong>maximum likelihood</strong>.','Read results through <strong>odds ratios</strong> and <strong>marginal effects</strong>, which depend on where you are on the curve.','With rare outcomes, <strong>accuracy misleads</strong>. Use recall, precision and AUC, and set the cut-off by the cost of errors.'],
 [('A logit coefficient of 0.7 on x has an odds ratio of about…',['0.7','1.4','2.0','0.5'],2,'\\(e^{0.7}=2.01\\): the odds roughly double for each unit rise in x.'),
  ('Why is accuracy a poor measure when 97% of firms survive?',['It cannot be calculated','Predicting no default for everyone is already 97% accurate','It ignores probabilities','It is always 50%'],1,'With imbalanced classes the trivial rule scores very high, so accuracy hides poor detection.'),
  ('Logit and probit generally give…',['Very different probabilities','Almost identical probabilities with coefficients on different scales','The same coefficients','Probabilities above 1'],1,'The logistic and normal curves are similar, differing mainly by a scale factor.')],
 ('/courses/qrm-04-ols-2.html','OLS Regression (Part 2)'),('/courses/qrm-06-model-accuracy.html','Testing and Model Accuracy'))
print(b0,b1,se1,odds,me,acc,base,auc,mcf,out,tp,fn,fp,tn)
