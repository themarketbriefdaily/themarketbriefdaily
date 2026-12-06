from lessonkit import *
import numpy as np
rng=np.random.default_rng(7);n=60
mk=rng.normal(.6,4.2,n); e=rng.normal(0,2.0,n); y=.2+1.2*mk+e
X=np.column_stack([np.ones(n),mk]);b=np.linalg.lstsq(X,y,rcond=None)[0]
res=y-X@b;ssr=(res**2).sum();sst=((y-y.mean())**2).sum();r2=1-ssr/sst;k=2
s2=ssr/(n-k);cov=s2*np.linalg.inv(X.T@X);se=np.sqrt(np.diag(cov));tt=b/se
from scipy import stats
pv=2*stats.t.sf(abs(tt),n-k);ar2=1-(1-r2)*(n-1)/(n-k);Fst=(r2/(k-1))/((1-r2)/(n-k))
cb=np.cov(mk,y,ddof=1)[0,1]/np.var(mk,ddof=1)
sc=scatter(mk,y,(b[0],b[1]),'Market return (%)','Stock return (%)')
body=r'''
<h2 id="model">The simple linear regression model</h2>
<p>Regression asks how one variable, the <strong>dependent variable</strong> \(y\), varies with another, the <strong>explanatory variable</strong> \(x\). The model is</p>
''' + F('Simple linear regression',r'y_i=\alpha+\beta x_i+\varepsilon_i,\qquad i=1,\dots,n','\(\alpha\) is the intercept, \(\beta\) the slope: the expected change in \(y\) for a one-unit change in \(x\). \(\varepsilon_i\) is the error: everything that moves \(y\) that is not \(x\).') + r'''
<p>In finance the best-known example is the <strong>market model</strong> of a stock's return on the market's return: \(\beta\) is the stock's market sensitivity and \(\alpha\) is the average return not explained by the market.</p>
<h2 id="estimation">Ordinary least squares</h2>
<p><strong>Ordinary least squares (OLS)</strong> chooses the line that minimises the sum of squared residuals \(\sum(y_i-a-bx_i)^2\). Setting derivatives to zero gives</p>
''' + F('OLS estimators',r'\hat\beta=\frac{\sum(x_i-\bar x)(y_i-\bar y)}{\sum(x_i-\bar x)^2}=\frac{\mathrm{Cov}(x,y)}{\mathrm{Var}(x)},\qquad \hat\alpha=\bar y-\hat\beta\bar x','With several regressors the same result is written in matrix form, \(\hat\beta=(X^\\top X)^{-1}X^\\top y\).') + r'''
<p>The slope is the covariance of \(x\) and \(y\) divided by the variance of \(x\): it scales the co-movement by how much \(x\) moves on its own. The fitted line always passes through the point of means \((\bar x,\bar y)\).</p>
<h2 id="example">A worked regression</h2>
<p>The data below are <strong>simulated</strong> for teaching: 60 months of market returns and a stock whose true market sensitivity is 1.2 and true alpha 0.2%, with noise. Because we generated the data, we know what the estimator should find.</p>
<div class="chart"><h3>Stock against market, 60 simulated months</h3><div class="csub">Each dot is a month. The brass line is the OLS fit.</div>@SC@</div>
<div class="scroll"><table><thead><tr><th>Term</th><th>Estimate</th><th>Std error</th><th>t</th><th>p-value</th></tr></thead><tbody>
<tr><td>Intercept (\(\alpha\))</td><td>@A@</td><td>@SEA@</td><td>@TA@</td><td>@PA@</td></tr>
<tr><td>Market (\(\beta\))</td><td>@B@</td><td>@SEB@</td><td>@TB@</td><td>&lt;0.001</td></tr></tbody></table></div>
<p>\(R^2=@R2@\), adjusted \(R^2=@AR2@\), residual standard error @RSE@%, \(F=@F@\) on 1 and 58 degrees of freedom. The slope estimate is @B@, close to the true 1.2, with a 95% confidence interval of [@BLO@, @BHI@], which contains it. The intercept is not statistically distinguishable from zero: with this much noise, a small alpha cannot be detected.</p>
<h2 id="fit">Measuring fit</h2>
''' + F('R-squared',r'R^2=1-\frac{SSR}{SST}=\frac{SSE}{SST}','The share of the variation in \(y\) explained by the regression. In a one-regressor model it equals the squared correlation.') + r'''
<p>\(R^2\) never falls when a regressor is added, so it rewards complexity. <strong>Adjusted \(R^2\)</strong>, \(1-(1-R^2)\frac{n-1}{n-k}\), penalises extra regressors. Remember also that a low \(R^2\) is normal in finance. Returns are mostly noise, and a regression with an \(R^2\) of 0.05 can still be economically important.</p>
<h2 id="inference">Inference on coefficients</h2>
<p>The standard error of a coefficient measures its sampling uncertainty. To test \(H_0:\beta=\beta_0\), form \(t=(\hat\beta-\beta_0)/SE(\hat\beta)\) and compare with a \(t_{n-k}\) distribution. The test \(H_0:\beta=0\) asks whether \(x\) has any linear relation to \(y\). The <strong>F-test</strong> tests all slopes jointly. Testing \(\beta=1\), "does this stock move one for one with the market?", is often more interesting: here \(t=(@B@-1)/@SEB@=@T1@\).</p>
<h2 id="assumptions">When OLS is the best estimator</h2>
<p>The <strong>Gauss-Markov theorem</strong> says that, under five conditions, OLS is the <strong>best linear unbiased estimator</strong> (BLUE): no other linear unbiased estimator has a smaller variance.</p>
<ol>
<li>The model is linear in the parameters and correctly specified.</li>
<li>The regressors are not perfectly collinear.</li>
<li>The errors have zero mean conditional on the regressors, so \(x\) is <strong>exogenous</strong>. This is the one that matters most.</li>
<li>The errors have constant variance (homoskedasticity).</li>
<li>The errors are uncorrelated across observations.</li>
</ol>
<p>Normal errors are needed only for exact small-sample t and F distributions. When assumptions 3 to 5 fail, the consequences differ in seriousness: failing 3 biases the estimates, while failing 4 or 5 leaves them unbiased but makes the standard errors wrong. Lesson 4 deals with each.</p>
''' + CO('Interpretation','A regression coefficient says how the average of \\(y\\) differs across values of \\(x\\), holding the other included regressors fixed. It is a causal effect only if the exogeneity assumption holds, which research design, not statistics, has to defend.','warn')
for k,val in {'SC':sc,'A':f'{b[0]:.2f}','B':f'{b[1]:.2f}','SEA':f'{se[0]:.2f}','SEB':f'{se[1]:.3f}','TA':f'{tt[0]:.2f}','PA':f'{pv[0]:.2f}','TB':f'{tt[1]:.1f}','R2':f'{r2:.2f}','AR2':f'{ar2:.2f}','RSE':f'{np.sqrt(s2):.2f}','F':f'{Fst:.0f}','BLO':f'{b[1]-2.0017*se[1]:.2f}','BHI':f'{b[1]+2.0017*se[1]:.2f}','T1':f'{(b[1]-1)/se[1]:.2f}'}.items(): body=body.replace('@'+k+'@',val)
lesson('quantitative-research-methods','03','qrm-03-ols','OLS Regression',
 'Simple linear regression, ordinary least squares, R-squared, inference on coefficients, the Gauss-Markov assumptions, with a worked market-model example.',
 'The workhorse of empirical finance: the linear model, how OLS finds the line, how to read a regression output, and the assumptions that make OLS the best linear unbiased estimator.',
 'A regression is a disciplined way of asking how much of the movement in one variable is associated with another.',
 [('model','The linear model'),('estimation','Ordinary least squares'),('example','A worked regression'),('fit','Measuring fit'),('inference','Inference on coefficients'),('assumptions','Gauss-Markov assumptions')],
 ['Specify the simple linear regression model and interpret its parameters.','Derive and compute the OLS estimators.','Read a regression output: coefficients, standard errors, t-statistics, R-squared and F.','Test hypotheses about coefficients.','State the Gauss-Markov assumptions and the consequences of violating them.'],
 body,
 ['OLS minimises squared residuals. The slope is <strong>Cov(x, y) / Var(x)</strong>.','\\(R^2\\) measures fit but <strong>rises mechanically</strong> with extra regressors. Use adjusted \\(R^2\\).','Use <strong>t-tests on coefficients</strong> and the F-test jointly. Test against meaningful values, not only zero.','Under the Gauss-Markov conditions OLS is <strong>BLUE</strong>. <strong>Exogeneity</strong> is the assumption that matters most.','A regression coefficient is an association unless the design makes it causal.'],
 [('In a simple regression, the OLS slope equals…',['Var(x)/Cov(x,y)','Cov(x,y)/Var(x)','Corr(x,y)','The mean of y'],1,'The slope scales the covariance by the variance of the regressor.'),
  ('Adding a regressor to a model always…',['Lowers R-squared','Raises or leaves unchanged R-squared','Raises adjusted R-squared','Reduces the standard errors'],1,'Unadjusted \\(R^2\\) cannot fall when a variable is added.'),
  ('Which Gauss-Markov violation biases the coefficient estimates?',['Heteroskedasticity','Autocorrelation','Regressors correlated with the error','Non-normal errors'],2,'If x is correlated with the error, OLS is biased and inconsistent. The others affect standard errors.'),
  ('A coefficient has t = 1.2 with 58 degrees of freedom. At 5% you…',['Reject the null of zero','Fail to reject the null of zero','Accept the alternative','Need more regressors'],1,'The critical value is about 2.0, so 1.2 is not significant.')],
 ('/courses/qrm-02-inference.html','Inference and Hypothesis Testing'),('/courses/qrm-04-ols-2.html','OLS Regression (Part 2)'))
print(b,se,tt,r2,cb)
