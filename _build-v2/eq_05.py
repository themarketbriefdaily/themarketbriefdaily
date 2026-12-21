from lessonkit import *
from eq5calc import *
tvs_ddm=ddm_tv/V_ddm*100; tvs_ri=ri_tv/V_ri*100; tvs_aeg=aeg_tv/V_aeg*100
bk=B0/V_ri*100; exp_ri=ri_exp/V_ri*100
V_ri_g0=B0+ri_exp+(RI6/r)/(1+r)**5
rows=''.join(f'<tr><td>{t}</td><td>{NI[t]:.1f}</td><td>{D[t]:.2f}</td><td>{B[t]:.1f}</td><td>{RI[t]:.2f}</td></tr>' for t in range(1,6))
body=r'''
<h2 id="one-value">One value, four routes</h2>
<p>Lessons 1 to 4 built four ways to value the same equity: the <strong>dividend discount model</strong> (DDM), the <strong>free cash flow to equity</strong> (FCFE) model, the <strong>residual income</strong> (RI) model and the <strong>abnormal earnings growth</strong> (AEG) model. They look different. The DDM discounts payouts, RI starts from book value and adds discounted excess profit, and AEG capitalises next year's earnings and adds discounted growth in excess of what reinvestment alone would produce.</p>
<p>They are not rival theories. Each is an algebraic rearrangement of the same present-value identity, joined by the <strong>clean-surplus relation</strong>, \(B_t=B_{t-1}+NI_t-D_t\). Given consistent forecasts of earnings, dividends and book value, they return <em>exactly</em> the same number. When analysts report different values from different models, the cause is almost never the model. It is inconsistent forecasts, or different terminal assumptions.</p>
''' + F('The four expressions of equity value',
r'''V_0=\sum_{t=1}^{\infty}\frac{D_t}{(1+r)^t}
=B_0+\sum_{t=1}^{\infty}\frac{NI_t-rB_{t-1}}{(1+r)^t}
=\frac{NI_1}{r}+\sum_{t=2}^{\infty}\frac{AEG_t}{r(1+r)^{t-1}}''',
'With full payout, FCFE equals dividends, so the FCFE model gives the DDM value. Where firms retain cash or buy back stock, FCFE is the measure that avoids guessing the payout policy.') + r'''
<h2 id="example">A worked reconciliation</h2>
<p>Take a firm with opening book equity of 100, a cost of equity of 10%, and a payout ratio of 40% of earnings. Forecasts for the next five years are below, with book value rolled forward by clean surplus. After year 5 earnings, dividends and book value all grow at \(g=3\%\) for ever. The terminal dividend is the one consistent with that steady state: \(D_6=NI_6-gB_5\).</p>
<div class="scroll"><table><thead><tr><th>Year</th><th>Earnings</th><th>Dividend</th><th>Closing book</th><th>Residual income</th></tr></thead><tbody>@ROWS@</tbody></table></div>
<p>Residual income is \(NI_t-rB_{t-1}\), so year 1 is \(14.0-0.10\times100=4.00\). Year 6 earnings are \(19.0\times1.03=19.57\), the year 6 dividend is \(19.57-0.03\times150.1=15.07\), and year 6 residual income is \(19.57-0.10\times150.1=4.56\).</p>
''' + EX('Value the equity four ways','Use the forecasts above with \(r=10\%\) and \(g=3\%\). Compute the DDM, FCFE, RI and AEG values.',
r'''<p><strong>DDM.</strong> The present value of the five dividends is @DDMEXP@. The terminal value at year 5 is \(D_6/(r-g)=15.07/0.07=215.2\), which is worth @DDMTV@ today. Total <strong>@V@</strong>.</p>
<p><strong>FCFE.</strong> Every dollar of free cash flow to equity is distributed in this set-up, so FCFE equals dividends and the value is the same @V@.</p>
<p><strong>RI.</strong> \(B_0=100\), plus the present value of five years of residual income (@RIEXP@), plus the terminal residual income stream \(4.56/0.07=65.1\) worth @RITV@ today. Total <strong>@V@</strong>.</p>
<p><strong>AEG.</strong> \(NI_1/r=140.0\). Abnormal earnings growth in years 2 to 6 is \(NI_t+rD_{t-1}-(1+r)NI_{t-1}\), giving 0.66, 0.57, -0.02, -0.08 and -0.57, worth @AEGEXP@ once each is divided by \(r(1+r)^{t-1}\). The terminal stream adds @AEGTV@. Total <strong>@V@</strong>.''',
'All four values equal @V@ per 100 of opening book, a price-to-book of @PB@.')+r'''
<h2 id="where-value-sits">Where each model puts the value</h2>
<p>The four totals are identical, but the models differ sharply in <em>how much of the value must be forecast beyond the explicit horizon</em>. That is the practical reason to prefer one over another. If an analyst is unsure about the long run, the model that has already banked most of the value in observable numbers is the safer anchor.</p>
<div class="chart"><h3>Share of value that sits in the terminal value</h3><div class="csub">Same firm, same forecasts, four models. Share of the @V@ total.</div><div id="ch-tv"></div></div>
<p>The DDM places @TD@% of value in the terminal value. RI starts from the balance sheet, so @BK@% of value is book equity that is observed today, @EXPR@% is explicit-period residual income, and only @TR@% is terminal. AEG capitalises next year's earnings first, so the long-run assumption carries only @TA@% of the value. This is why practitioners often prefer RI or AEG for mature companies with stable accounting, and the DDM or FCFE for firms where the accounting is distorted or the payout is the real object of interest.</p>
''' + CO('Concept','A model that puts less value in the terminal value is not more accurate. It is less sensitive to the terminal assumption, which is a different benefit. If the book value or the near-term earnings are wrong, an RI valuation inherits those errors in full.') + r'''
<h2 id="disagree">Why models disagree in practice</h2>
<p>Analysts who run several models on one company routinely get different answers. The checklist below covers nearly every case.</p>
<ul>
<li><strong>Different terminal assumptions.</strong> Applying a perpetual growth rate in one model and a fade to zero residual income in another is a choice about the long run, not a feature of the model.</li>
<li><strong>Inconsistent forecasts.</strong> If earnings, dividends and book value do not satisfy clean surplus, the models are valuing three different firms. Dirty-surplus items such as some pension and currency adjustments reach equity without passing through earnings and must be added back or tracked.</li>
<li><strong>Different discount rates.</strong> Using a firm-level WACC in a model for equity cash flows, or a stale cost of equity after leverage changes, breaks equivalence.</li>
<li><strong>Payout and financing assumptions.</strong> If dividends are set independently of earnings and investment, the implied net equity issuance or cash build must be consistent with the discount rate.</li>
<li><strong>Accounting that is not value-neutral.</strong> Conservative accounting lowers book value now and raises later residual income, but the total value is unchanged. A model that ignores the offset misstates it.</li>
</ul>
''' + EX('A terminal assumption that changes the answer','Keep the same forecasts, but in the RI model assume residual income stops growing after year 6 (\(g=0\)) while the DDM keeps \(g=3\%\). What does RI give?',
'<p>Terminal residual income is \(4.56/0.10=45.6\) at year 5, worth \(45.6/1.1^5=28.3\) today. The RI value is \(100+18.16+28.3=\) <strong>@VG0@</strong>, against @V@ before.</p><p>The gap of @GAP@ is not an error in either model. It is the value of three per cent perpetual growth in excess profit. Reconciliation means putting both models on the same terminal assumption first.</p>','Disagreement of @GAP@ traced to the terminal growth assumption',tag='Reconciliation exercise')+r'''
<h2 id="process">A reconciliation routine</h2>
<ol>
<li>Write down one set of forecasts for earnings, dividends (or net payout) and net investment, and roll book value forward with clean surplus.</li>
<li>Choose one cost of equity and one terminal growth rate, and apply them everywhere.</li>
<li>Value with two models. If they differ, the difference locates an inconsistency: check clean surplus first, then terminal assumptions, then the discount rate.</li>
<li>Only then compare with the market price. A gap to price is information about expectations. A gap between your own models is a bug.</li>
</ol>
'''
for k,v in {'ROWS':rows,'V':f'{V_ddm:.1f}','DDMEXP':f'{ddm_exp:.1f}','DDMTV':f'{ddm_tv:.1f}','RIEXP':f'{ri_exp:.1f}','RITV':f'{ri_tv:.1f}','AEGEXP':f'{aeg_exp:.1f}','AEGTV':f'{aeg_tv:.1f}','PB':f'{V_ddm/B0:.2f}x','TD':f'{tvs_ddm:.0f}','BK':f'{bk:.0f}','EXPR':f'{exp_ri:.0f}','TR':f'{tvs_ri:.0f}','TA':f'{tvs_aeg:.0f}','VG0':f'{V_ri_g0:.1f}','GAP':f'{V_ddm-V_ri_g0:.1f}'}.items(): body=body.replace('@'+k+'@',v)
body+='''<script src="/assets/mbd-charts.js?v=2"></script><script>MBD.bar(document.getElementById('ch-tv'),{labels:['DDM','FCFE','Residual income','AEG'],series:[{name:'Terminal value share',color:'#118A5E',values:[%.1f,%.1f,%.1f,%.1f]}],fmt:function(v){return v.toFixed(0)+'%%'},valueLabels:true});</script>'''%(tvs_ddm,tvs_ddm,tvs_ri,tvs_aeg)
lesson('equity-analysis','05','equity-analysis-05-reconciliation','Reconciliation of Valuation Models',
 'Why the dividend, FCFE, residual income and abnormal earnings growth models give the same value, where each puts the value, and how to trace disagreements.',
 'The four valuation models are one identity written four ways. This lesson proves it on a worked firm, shows where each model places the value, and gives a routine for tracing disagreement.',
 'If your models disagree, one of your assumptions disagrees with itself.',
 [('one-value','One value, four routes'),('example','A worked reconciliation'),('where-value-sits','Where each model puts the value'),('disagree','Why models disagree'),('process','A reconciliation routine')],
 ['Show that the DDM, FCFE, RI and AEG models are algebraically equivalent under clean surplus.','Value one firm with all four models and reconcile the results.','Explain how much of each model\'s value rests on the terminal value.','Diagnose the common causes of disagreement between models.'],
 body,
 ['DDM, FCFE, RI and AEG are the <strong>same present-value identity</strong>. With consistent forecasts they match exactly.','Where they differ, the cause is inconsistent forecasts, a different <strong>terminal assumption</strong> or a different discount rate.','RI and AEG put more of the value in observable numbers, so they are <strong>less sensitive to the terminal assumption</strong>. They are not more accurate.','Reconcile your own models before you compare to the market price.'],
 [('Two models give different values for the same firm. What should you check first?',['The choice of software','Whether forecasts satisfy clean surplus and share one terminal assumption and discount rate','Which model has the higher value','The firm\'s credit rating'],1,'Equivalence holds only when earnings, dividends and book value satisfy clean surplus and the models share terminal assumptions and the discount rate.'),
  ('Why does the residual income model carry less terminal-value risk than the DDM?',['It uses a lower discount rate','It starts from book value and near-term residual income, so less value is in the long run','It ignores growth','It does not need forecasts'],1,'RI begins with observed book equity, so a smaller share of value depends on the terminal assumption.'),
  ('An analyst applies zero growth to terminal residual income but 3% growth to terminal dividends. The RI value is lower. This is…',['A flaw in the RI model','A true difference between the two models','An inconsistent terminal assumption','Evidence the stock is overvalued'],2,'The difference comes from different long-run assumptions, not from the models themselves.')],
 ('/courses/equity-analysis-04-value-drivers.html','Abnormal Earnings Growth and Model Reconciliation'),('/courses/equity-analysis-06-forecasting.html','Forecasting and Business Environment Analysis'))
