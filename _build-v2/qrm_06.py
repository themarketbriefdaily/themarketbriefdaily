from lessonkit import *
import numpy as np
from scipy import stats
rng=np.random.default_rng(21)
f=lambda x:1.5*np.sin(x)+0.3*x
n=30;xt=np.sort(rng.uniform(0,6,n));yt=f(xt)+rng.normal(0,.7,n)
xo=rng.uniform(0,6,2000);yo=f(xo)+rng.normal(0,.7,2000)
degs=list(range(1,11));ins=[];oos=[];aic=[];bic=[];cv=[]
def fit(x,y,d): return np.polyfit((x-3)/3,y,d)
def pr(c,x): return np.polyval(c,(x-3)/3)
for d in degs:
    c=fit(xt,yt,d);r=yt-pr(c,xt);ins.append(np.sqrt((r**2).mean()));oos.append(np.sqrt(((yo-pr(c,xo))**2).mean()))
    k=d+1;ssr=(r**2).sum();aic.append(n*np.log(ssr/n)+2*k);bic.append(n*np.log(ssr/n)+k*np.log(n))
    # 5-fold CV
    idx=rng.permutation(n);folds=np.array_split(idx,5);e=0
    for fo in folds:
        tr=np.setdiff1d(idx,fo);cc=fit(xt[tr],yt[tr],d);e+=((yt[fo]-pr(cc,xt[fo]))**2).sum()
    cv.append(np.sqrt(e/n))
best_oos=degs[int(np.argmin(oos))];best_cv=degs[int(np.argmin(cv))];best_aic=degs[int(np.argmin(aic))];best_bic=degs[int(np.argmin(bic))]
# F-test deg1 vs deg3 nested
def ssr(d): c=fit(xt,yt,d);return ((yt-pr(c,xt))**2).sum()
s1,s3=ssr(1),ssr(3);Fs=((s1-s3)/2)/(s3/(n-4));pF=stats.f.sf(Fs,2,n-4)
body=r'''
<h2 id="insample">In-sample fit is not accuracy</h2>
<p>A model that fits the data it was built on is not necessarily a model that predicts. Add enough parameters and any model will fit any dataset: with \(n\) observations a polynomial of degree \(n-1\) passes through every point. What matters for research and for money is <strong>out-of-sample</strong> accuracy: performance on data that played no part in choosing the model.</p>
<p>The decomposition of prediction error into <strong>bias</strong> (the model is too simple to capture the truth) and <strong>variance</strong> (the model chases noise in this particular sample) explains the pattern. Simple models have high bias and low variance; flexible models the reverse. Out-of-sample error is lowest in between.</p>
<h2 id="overfit">Overfitting, demonstrated</h2>
<p>The experiment below uses <strong>simulated</strong> data. The true relationship is a smooth curve plus noise. We fit polynomials of degree 1 to 10 to 30 observations, then measure error on 2,000 fresh observations from the same process.</p>
<div class="chart"><h3>Error against model complexity</h3><div class="csub">Root mean squared error, in-sample (30 points) against out-of-sample (2,000 fresh points).</div><div id="ch-of"></div></div>
<p>In-sample error falls steadily as the polynomial gets more flexible: from @I1@ at degree 1 to @I10@ at degree 10. Out-of-sample error falls at first, bottoms out at degree @BO@ (@OO@), then rises, reaching @O10@ at degree 10. Anyone who picks the model with the best in-sample fit picks one of the worst models out of sample. The noise in the data is 0.7, so no model can honestly achieve less than 0.7 out of sample, and the in-sample figure of @I10@ is not accuracy: it is memorisation.</p>
<h2 id="select">Choosing a model without peeking</h2>
<ul>
<li><strong>Train / validation / test split.</strong> Fit on the training set, choose among models on the validation set, and report once on a test set that was never used. Looking at the test set to make choices turns it into another validation set.</li>
<li><strong>k-fold cross-validation.</strong> Split the data into \(k\) parts, fit on \(k-1\), test on the remaining one, and rotate. With 5-fold cross-validation on these 30 points the preferred degree is @BCV@.</li>
<li><strong>Walk-forward (rolling) validation for time series.</strong> Random splits leak the future into the past. Always train on earlier data and test on later data, re-estimating as time moves forward.</li>
<li><strong>Information criteria.</strong> AIC, \(n\ln(SSR/n)+2k\), and BIC, \(n\ln(SSR/n)+k\ln n\), penalise parameters. Here AIC picks degree @BA@ and BIC degree @BB@. BIC penalises complexity more heavily.</li>
</ul>
<h2 id="nested">Testing nested models</h2>
<p>To ask whether extra terms are worth including, compare nested models. For linear models use the <strong>F-test</strong>:</p>
''' + F('F-test for added regressors',r'F=\frac{(SSR_R-SSR_U)/q}{SSR_U/(n-k_U)}\ \sim\ F_{q,\,n-k_U}','where \(q\) is the number of restrictions. For maximum likelihood models, the <strong>likelihood ratio test</strong> uses \(2(\ell_U-\ell_R)\sim\chi^2_q\).') + EX('Do the extra terms help?','Compare a straight line (degree 1) with a cubic (degree 3) on the 30 training points.',
r'''<p>\(SSR\) falls from @S1@ to @S3@. \(F=\frac{(@S1@-@S3@)/2}{@S3@/26}=@FF@\), with a p-value of <strong>@PF@</strong>. The cubic is a significant improvement over a straight line, consistent with the true curve being non-linear.''','Reject the straight-line model: F = @FF@, p = @PF@')+r'''
<h2 id="metrics">Choosing the measure of accuracy</h2>
<div class="scroll"><table><thead><tr><th>Task</th><th>Common measures</th><th>Note</th></tr></thead><tbody>
<tr><td>Forecasting a number</td><td>RMSE, MAE, out-of-sample \(R^2\)</td><td>RMSE punishes large errors more than MAE</td></tr>
<tr><td>Classifying</td><td>Accuracy, precision, recall, AUC</td><td>Choose by cost of each error</td></tr>
<tr><td>Probabilities</td><td>Log loss, Brier score, calibration</td><td>A well-ranked model can still be badly calibrated</td></tr>
<tr><td>Trading rule</td><td>Net return, Sharpe, drawdown, turnover</td><td>After costs and out of sample</td></tr></tbody></table></div>
<p>Out-of-sample \(R^2\) in finance is typically tiny. A monthly return forecast with a true out-of-sample \(R^2\) of 0.5% can still be economically valuable, but only if it holds up under realistic costs.</p>
<h2 id="snooping">Data snooping and the replication problem</h2>
<p>The out-of-sample discipline protects against overfitting a <em>single</em> model. It does not protect against trying a thousand models and reporting the best, which is <strong>data snooping</strong>. The cure is the multiple-testing discipline from Lesson 2: record everything you try, adjust for it, and treat results found by search as hypotheses to be tested on new data. The placebo test used in the Gotobi study on this site follows that logic: it asks how often random timing would produce a result as good, and the answer, not the headline return, is the evidence.</p>
''' + CO('Rule','If a number is flattering and you chose it after seeing the data, it is a hypothesis. It becomes a finding only when it survives data it has not seen.','warn')
for k,val in {'I1':f'{ins[0]:.2f}','I10':f'{ins[-1]:.2f}','BO':str(best_oos),'OO':f'{min(oos):.2f}','O10':f'{oos[-1]:.2f}','BCV':str(best_cv),'BA':str(best_aic),'BB':str(best_bic),'S1':f'{s1:.1f}','S3':f'{s3:.1f}','FF':f'{Fs:.1f}','PF':('%.4f'%pF if pF>=.0001 else '<0.0001')}.items(): body=body.replace('@'+k+'@',val)
body+='''<script src="/assets/mbd-charts.js?v=2"></script><script>MBD.line(document.getElementById('ch-of'),{x:%s,series:[{name:'In-sample',color:'#118A5E',values:%s},{name:'Out-of-sample',color:'#C28A2C',values:%s}],fmt:function(v){return v.toFixed(2)},xlabel:'Polynomial degree',xfmt:function(v){return v}});</script>'''%(degs,[float(round(v,3)) for v in ins],[float(round(min(v,8),3)) for v in oos])
lesson('quantitative-research-methods','06','qrm-06-model-accuracy','Testing and Model Accuracy',
 'In-sample against out-of-sample accuracy, overfitting, cross-validation, information criteria, nested-model tests, accuracy metrics and data snooping.',
 'How to know whether a model works: why in-sample fit misleads, how overfitting shows up, the tools for honest validation, and why searching many models invalidates the best one.',
 'Accuracy is what a model does on data it has never seen.',
 [('insample','In-sample is not accuracy'),('overfit','Overfitting, demonstrated'),('select','Choosing a model'),('nested','Testing nested models'),('metrics','Accuracy measures'),('snooping','Data snooping')],
 ['Distinguish in-sample fit from out-of-sample accuracy and explain the bias-variance trade-off.','Detect overfitting and choose models by validation, cross-validation and information criteria.','Test nested models with F and likelihood ratio tests.','Select accuracy measures suited to the task.','Explain data snooping and how to guard against it.'],
 body,
 ['<strong>In-sample fit always improves with complexity</strong>. Out-of-sample error does not.','Hold out data, use <strong>cross-validation</strong> and, for time series, <strong>walk-forward</strong> tests that never use the future.','<strong>F and likelihood ratio tests</strong> compare nested models; AIC and BIC penalise parameters.','Choose the accuracy measure that matches the <strong>cost of errors</strong>.','Searching many models and reporting the best is <strong>data snooping</strong>. Correct for the search.'],
 [('As a polynomial\'s degree rises, in-sample error…',['Rises','Falls or stays level','Is unchanged','Becomes negative'],1,'A more flexible model can always fit the training data at least as well.'),
  ('Why not use random cross-validation folds on a return series?',['It is too slow','It lets future information leak into the training set','It ignores bias','It lowers the sample size'],1,'Time order matters. Train on the past and test on the future.'),
  ('BIC differs from AIC in that it…',['Ignores parameters','Penalises extra parameters more heavily as n grows','Uses the test set','Cannot be computed for regressions'],1,'BIC\'s penalty is \\(k\\ln n\\), larger than AIC\'s \\(2k\\) once n exceeds about 8.'),
  ('You test 200 trading rules and report the best Sharpe ratio. The main risk is…',['Heteroskedasticity','Data snooping','Multicollinearity','Endogeneity'],1,'The best of many is partly luck, so its in-sample performance is overstated.')],
 ('/courses/qrm-05-binary-choice.html','Binary Choice Models'),('/courses/qrm-07-data-collection.html','Data Collection'))
print(ins,oos,cv,aic,bic,Fs,pF)
