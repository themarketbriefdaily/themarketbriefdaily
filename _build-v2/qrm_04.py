from lessonkit import *
import numpy as np, statsmodels.api as sm
from statsmodels.stats.stattools import durbin_watson
rng=np.random.default_rng(11)
# multicollinearity
rho=.95;vif=1/(1-rho**2)
# heteroskedasticity
n=400;x=rng.uniform(1,10,n);y=2+1.5*x+rng.normal(0,1,n)*x*.5
m=sm.OLS(y,sm.add_constant(x)).fit();mr=sm.OLS(y,sm.add_constant(x)).fit(cov_type='HC1')
se_ols=m.bse[1];se_rob=mr.bse[1]
# autocorrelation
T=300;u=np.zeros(T)
for t in range(1,T): u[t]=.6*u[t-1]+rng.normal()
xx=np.zeros(T)
for t in range(1,T): xx[t]=.6*xx[t-1]+rng.normal()
yy=1+.5*xx+u
ma=sm.OLS(yy,sm.add_constant(xx)).fit();dw=durbin_watson(ma.resid);mn=sm.OLS(yy,sm.add_constant(xx)).fit(cov_type='HAC',cov_kwds={'maxlags':6})
# omitted variable bias
N=2000;z=rng.normal(size=N);x1=.6*z+rng.normal(size=N)*.8;yv=1+1.0*x1+1.5*z+rng.normal(size=N)
b_short=sm.OLS(yv,sm.add_constant(x1)).fit().params[1];b_long=sm.OLS(yv,sm.add_constant(np.column_stack([x1,z]))).fit().params[1]
delta=np.cov(x1,z)[0,1]/np.var(x1,ddof=1)  # slope of z on x1
# spurious
R2=[];sig=0;sigd=0;K=1000;L=250
for i in range(K):
    a=np.cumsum(rng.normal(size=L));b=np.cumsum(rng.normal(size=L))
    f=sm.OLS(a,sm.add_constant(b)).fit();R2.append(f.rsquared);sig+=abs(f.tvalues[1])>1.96
    f2=sm.OLS(np.diff(a),sm.add_constant(np.diff(b))).fit();sigd+=abs(f2.tvalues[1])>1.96
body=r'''
<h2 id="multi">Multiple regression</h2>
<p>Real questions involve several drivers at once. The multiple regression model adds regressors:</p>
''' + F('Multiple regression',r'y_i=\beta_0+\beta_1x_{1i}+\beta_2x_{2i}+\dots+\beta_kx_{ki}+\varepsilon_i','Each slope is the effect of its regressor <em>holding the others constant</em>. In matrix form \(\hat\beta=(X^\\top X)^{-1}X^\\top y\).') + r'''
<p>Including a variable changes the interpretation of the others. Regressors can be continuous, or <strong>dummy variables</strong> that equal 1 for a category (a recession, a sector, a post-event period) and 0 otherwise. An <strong>interaction term</strong>, \(x_1\times x_2\), lets the effect of one variable depend on another. <strong>Logarithms</strong> change the interpretation: in a log-log regression the slope is an elasticity.</p>
<p>The rest of this lesson covers what goes wrong, in order of seriousness. Bias is worse than imprecision, so we start with the problems that bias coefficients.</p>
<h2 id="ovb">Omitted variables</h2>
<p>If a variable that affects \(y\) and is correlated with an included regressor is left out, the included coefficient absorbs part of its effect. In a model with true effects \(\beta_1\) on \(x_1\) and \(\beta_2\) on the omitted \(z\), the short regression estimates</p>
''' + F('Omitted variable bias',r'\hat\beta_1^{short}\ \to\ \beta_1+\beta_2\,\delta,\qquad \delta=\frac{\mathrm{Cov}(x_1,z)}{\mathrm{Var}(x_1)}','The bias has the sign of \(\beta_2\times\delta\). It does not shrink with more data.') + EX('Simulate the bias','Data are generated with \(y=1+1.0\,x_1+1.5\,z+\varepsilon\), and \(z\) is positively correlated with \(x_1\). Regress \(y\) on \(x_1\) alone and then on both.',
r'''<p>With \(z\) omitted the slope on \(x_1\) is <strong>@BS@</strong>. Including \(z\) gives <strong>@BL@</strong>, close to the true 1.0. The bias of about @BIAS@ matches \(\beta_2\delta=1.5\times@DEL@\).''','Leaving out a correlated driver overstates the slope by about @BIAS@ (simulated data, true value 1.0)')+r'''
<h2 id="endog">Endogeneity</h2>
<p>Omitted variables are one source of <strong>endogeneity</strong>: a regressor correlated with the error term. Others are <strong>measurement error</strong> in the regressor (which biases the slope toward zero) and <strong>simultaneity</strong> (\(y\) also affects \(x\), as with prices and quantities). The usual remedies are better controls, panel methods with fixed effects, natural experiments, and <strong>instrumental variables</strong>: a variable correlated with the regressor but affecting \(y\) only through it. All need an argument from economics, since no statistic can prove an instrument is valid.</p>
<h2 id="collinearity">Multicollinearity</h2>
<p>When regressors are highly correlated, OLS cannot separate their effects. Estimates are still unbiased, but their standard errors blow up. The <strong>variance inflation factor</strong> measures it:</p>
''' + F('Variance inflation factor',r'VIF_j=\frac{1}{1-R_j^2}','where \(R_j^2\) comes from regressing \(x_j\) on the other regressors. A VIF above about 10 is a conventional warning.') + r'''
<p>With two regressors correlated at 0.95, \(VIF=1/(1-0.95^2)=@VIF@\), so the standard error is about @SQ@ times what it would be with uncorrelated regressors. The cure is not to drop a variable that theory says belongs, but to recognise that the data cannot answer the question, or to combine the variables.</p>
<h2 id="hetero">Heteroskedasticity</h2>
<p>When the error variance changes with the regressors, OLS stays unbiased but the usual standard errors are wrong. Tests include <strong>Breusch-Pagan</strong> and <strong>White</strong>. The standard fix is <strong>heteroskedasticity-robust (White) standard errors</strong>. In a simulation where the error spread grows with \(x\), the conventional standard error on the slope is @SEO@ and the robust one is @SER@, so the conventional one is @HR@ the robust value.</p>
<h2 id="auto">Autocorrelation</h2>
<p>In time series, errors are often correlated through time. The <strong>Durbin-Watson</strong> statistic is about \(2(1-\hat\rho)\): near 2 means none, well below 2 positive autocorrelation. For simulated data with errors of persistence 0.6, \(DW=@DW@\). Conventional standard errors on the slope are @SEA2@ against @SEN@ with the <strong>Newey-West</strong> correction, which allows for both heteroskedasticity and autocorrelation. Ignoring it makes coefficients look more significant than they are.</p>
<h2 id="spurious">Spurious regression</h2>
<p>The most dangerous problem in financial time series: regressing one <strong>non-stationary</strong> series (a random walk, such as a price level) on another can give a high \(R^2\) and significant coefficients between series that are unrelated by construction (Granger and Newbold, 1974). A test on 1,000 pairs of independent random walks of length 250 shows it:</p>
<div class="chart"><h3>Share of unrelated pairs that look "significant"</h3><div class="csub">1,000 simulated pairs of independent series, |t| above 1.96.</div><div id="ch-sp"></div></div>
<p>Regressing the levels, @S1@% of the unrelated pairs appear significant at 5%, with an average \(R^2\) of @AR@. Regressing the <em>changes</em> brings the rate back to @S2@%, as it should be. Always test stationarity, and work with returns or differences unless the series are shown to be cointegrated.</p>
''' + CO('Diagnostic habit','Plot the residuals. Against fitted values they show non-linearity and changing variance; against time they show autocorrelation and structural breaks. A regression with a high \\(R^2\\) and a residual plot that is not random is a warning, not a result.','warn')
for k,val in {'BS':f'{b_short:.2f}','BL':f'{b_long:.2f}','BIAS':f'{b_short-1:.2f}','DEL':f'{delta:.2f}','VIF':f'{vif:.1f}','SQ':f'{np.sqrt(vif):.1f}','SEO':f'{se_ols:.3f}','SER':f'{se_rob:.3f}','HR':('about %.0f%% of'%(se_ols/se_rob*100)),'DW':f'{dw:.2f}','SEA2':f'{ma.bse[1]:.3f}','SEN':f'{mn.bse[1]:.3f}','S1':f'{sig/K*100:.0f}','S2':f'{sigd/K*100:.0f}','AR':f'{np.mean(R2):.2f}'}.items(): body=body.replace('@'+k+'@',val)
body+='''<script src="/assets/mbd-charts.js?v=2"></script><script>MBD.bar(document.getElementById('ch-sp'),{labels:['Regressing levels','Regressing changes'],series:[{name:'Share significant',colors:['#C28A2C','#118A5E'],values:[%.1f,%.1f]}],fmt:function(v){return v.toFixed(0)+'%%'},valueLabels:true,ref:[{v:5,label:'Expected by chance, 5%%'}]});</script>'''%(sig/K*100,sigd/K*100)
lesson('quantitative-research-methods','04','qrm-04-ols-2','OLS Regression (Part 2)',
 'Multiple regression, dummies and interactions, omitted variable bias, endogeneity, multicollinearity, heteroskedasticity, autocorrelation and spurious regression.',
 'What goes wrong with OLS in practice, ranked by seriousness: biased coefficients first, wrong standard errors second, and the spurious-regression trap in time series.',
 'A good regression is not one with a high R-squared. It is one whose assumptions you have checked.',
 [('multi','Multiple regression'),('ovb','Omitted variables'),('endog','Endogeneity'),('collinearity','Multicollinearity'),('hetero','Heteroskedasticity'),('auto','Autocorrelation'),('spurious','Spurious regression')],
 ['Specify and interpret a multiple regression with dummies, interactions and logs.','Calculate and sign omitted variable bias.','Diagnose multicollinearity, heteroskedasticity and autocorrelation and apply robust standard errors.','Explain endogeneity and the logic of instruments.','Avoid spurious regressions in non-stationary time series.'],
 body,
 ['Slopes in multiple regression are effects <strong>holding the other regressors constant</strong>.','<strong>Omitted variables and endogeneity bias</strong> the estimates, and more data does not fix them.','<strong>Multicollinearity, heteroskedasticity and autocorrelation</strong> leave estimates unbiased but distort standard errors. Use VIF, robust and Newey-West errors.','Regressions on <strong>non-stationary levels</strong> can look significant by chance. Use changes unless cointegrated.'],
 [('Omitting a variable that is positively correlated with x and has a positive effect on y makes the slope on x…',['Biased downward','Biased upward','Unbiased','Zero'],1,'The bias is \\(\\beta_2\\delta\\), which is positive when both are positive.'),
  ('Robust (White) standard errors address…',['Omitted variables','Heteroskedasticity','Endogeneity','Non-stationarity'],1,'They correct standard errors when error variance is not constant. They do not fix bias.'),
  ('A Durbin-Watson statistic of 0.8 suggests…',['No autocorrelation','Positive autocorrelation','Negative autocorrelation','Multicollinearity'],1,'DW well below 2 indicates positive first-order autocorrelation.'),
  ('Two independent random walks are regressed in levels. We expect…',['An R-squared near zero','Significant-looking results far more often than 5%','Exactly 5% rejections','A negative slope'],1,'Regressions of non-stationary series produce spurious significance.')],
 ('/courses/qrm-03-ols.html','OLS Regression'),('/courses/qrm-05-binary-choice.html','Binary Choice Models'))
print(b_short,b_long,delta,vif,se_ols,se_rob,dw,ma.bse[1],mn.bse[1],sig/K,sigd/K,np.mean(R2))
