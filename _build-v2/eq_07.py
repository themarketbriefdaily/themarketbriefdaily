from lessonkit import *
from math import sqrt
def oj(P,e1,e2,d1,g):
    A=.5*(g+d1/P); return A+sqrt(A*A+(e1/P)*((e2-e1)/e1-g))
P,e1,e2,d1=50.0,3.0,3.45,1.2
r4=oj(P,e1,e2,d1,.04)
gs=[0,.02,.03,.04,.05]; rs=[oj(P,e1,e2,d1,g)*100 for g in gs]
easton=sqrt((e2-e1)/P)
# check consistency: price from r4
g=.04; AEG2=e2+r4*d1-(1+r4)*e1; Pchk=e1/r4+AEG2/(r4*(r4-g))
r=.10;om=.6;ga=.5;B0=100;xa=4.0;nu=1.5
a1=om/(1+r-om);a2=(1+r)/((1+r-om)*(1+r-ga));Voh=B0+a1*xa+a2*nu
xa1=om*xa+nu; 
body=r'''
<h2 id="ohlson">The Ohlson model</h2>
<p>The residual income model says value is book value plus the present value of expected residual income. That is an identity, but it is not yet usable, because it needs a forecast of residual income at every future date. <strong>Ohlson (1995)</strong> made it usable by adding a simple, testable assumption about <em>how abnormal earnings evolve</em>.</p>
<p>Define abnormal earnings (residual income) as \(x^a_t=NI_t-rB_{t-1}\). Ohlson assumed that abnormal earnings follow a first-order process that also depends on a variable \(\nu_t\) capturing information not yet in current earnings:</p>
''' + F('Linear information dynamics',r'''x^a_{t+1}=\omega\,x^a_t+\nu_t+\varepsilon_{1,t+1},\qquad \nu_{t+1}=\gamma\,\nu_t+\varepsilon_{2,t+1}''','Both persistence parameters satisfy \(0\le\omega<1\) and \(0\le\gamma<1\). The shocks \(\varepsilon\) have zero mean. \(\nu_t\) is "other information": analyst forecasts, order books, anything that predicts future abnormal earnings but is not in this year\'s accounts.') + r'''
<p>Here \(\omega\) is the <strong>persistence of abnormal earnings</strong>: how much of this year's excess profit is expected to survive next year. If \(\omega=0\), excess profit disappears at once; as \(\omega\to1\) it becomes permanent. This is the same mean-reversion idea as Lesson 6, now written as a parameter.</p>
<p>Substituting these dynamics into the residual income model gives a closed form:</p>
''' + F('Ohlson valuation',r'V_t=B_t+\alpha_1\,x^a_t+\alpha_2\,\nu_t,\qquad \alpha_1=\frac{\omega}{R-\omega},\quad \alpha_2=\frac{R}{(R-\omega)(R-\gamma)}','with \(R=1+r\). Value is book value, plus a multiple of current abnormal earnings, plus a multiple of the other-information variable.') + EX('Value a firm with the Ohlson model',
'Book value is 100, \(r=10\%\), current abnormal earnings are 4.0 and other information \(\nu\) is 1.5. Persistence is \(\omega=0.6\) and \(\gamma=0.5\).',
r'''<p>\(R=1.10\). \(\alpha_1=0.6/(1.10-0.6)=@A1@\). \(\alpha_2=1.10/\big[(1.10-0.6)(1.10-0.5)\big]=@A2@\).</p>
<p>\(V=100+@A1@\times4.0+@A2@\times1.5=\) <strong>@V@</strong>.</p>
<p>Next year's expected abnormal earnings are \(\omega x^a+\nu=0.6\times4.0+1.5=@XA1@\).''','Value of @V@ against a book value of 100')+r'''
<p>Two lessons follow. First, with high persistence a unit of current abnormal earnings is worth a lot more than a unit of earnings that is expected to vanish: \(\alpha_1\) rises steeply as \(\omega\to1\). Second, if \(\nu\) is ignored, as it is in many empirical tests, the model understates the value of firms whose profits are about to rise or fall.</p>
<h2 id="forward">Forward earnings growth</h2>
<p>Ohlson's \(\nu\) is a clever device but is hard to measure. <strong>Ohlson and Juettner-Nauroth (2005)</strong> reformulated the valuation in terms of quantities analysts actually publish: <em>forward earnings forecasts</em> and <em>expected growth</em>. The building block is the abnormal earnings growth from the AEG model:</p>
''' + F('Abnormal earnings growth',r'AEG_{t}=eps_{t}+r\,dps_{t-1}-(1+r)\,eps_{t-1}','Earnings growth above the growth that would come from reinvesting last year\'s dividend at the cost of equity. Zero AEG means the firm earns exactly its cost of capital on retained earnings.') + r'''
<p>If, after year 2, abnormal earnings growth is expected to grow at a constant long-run rate \(g\), the AEG valuation sums to</p>
''' + F('Ohlson–Juettner-Nauroth valuation',r'P_0=\frac{eps_1}{r}+\frac{eps_2+r\,dps_1-(1+r)\,eps_1}{r\,(r-g)}') + r'''
<p>This is useful in both directions. Given a cost of equity, it values the firm. Given the <em>price</em>, it can be solved for the <strong>implied cost of equity</strong>, the return the market is pricing in. Rearranging into a quadratic in \(r\) gives</p>
''' + F('Implied cost of equity',r'r=A+\sqrt{A^2+\frac{eps_1}{P_0}\,(g_2-g)},\qquad A=\tfrac12\Big(g+\frac{dps_1}{P_0}\Big),\quad g_2=\frac{eps_2-eps_1}{eps_1}','\(g_2\) is the forecast short-term earnings growth. \(g\) is the long-run growth in abnormal earnings, commonly set near long-run inflation or the risk-free rate less a margin.') + EX('Back out the cost of equity from price','A share trades at 50. Analysts forecast earnings per share of 3.00 next year and 3.45 the year after, with a dividend of 1.20 next year. Assume long-run abnormal earnings growth of 4%.',
r'''<p>\(g_2=(3.45-3.00)/3.00=15\%\). \(A=\tfrac12(0.04+1.20/50)=0.032\). \((eps_1/P_0)(g_2-g)=0.06\times0.11=0.0066\).</p>
<p>\(r=0.032+\sqrt{0.032^2+0.0066}=0.032+0.0873=\) <strong>@R4@</strong>.</p>
<p>Check: with this \(r\), \(P_0=eps_1/r+AEG_2/[r(r-g)]=@PCHK@\), which matches the price.''','Implied cost of equity of @R4@')+r'''
<h2 id="sensitivity">Sensitivity and a special case</h2>
<p>The implied return depends on the assumed long-run growth. Holding price and forecasts fixed, the answer moves with \(g\):</p>
<div class="chart"><h3>Implied cost of equity against long-run growth</h3><div class="csub">Price 50, forecasts as in the example.</div><div id="ch-oj"></div></div>
<p>Higher assumed growth implies a <em>higher</em> required return, because for a given price, more future growth must be offset by a higher discount rate. This is the opposite of what many people expect, and it is the reason to report the assumption alongside the estimate.</p>
<p>When \(g=0\) and there is no dividend, the formula reduces to the <strong>modified PEG ratio</strong> of Easton (2004): \(r=\sqrt{(eps_2-eps_1)/P_0}\). On these numbers that is @EAST@. It is simple, but it ignores dividends and any long-run growth, so it understates the return when either is material.</p>
''' + CO('Limits','The Ohlson model is sensitive to \(\omega\) and \(\gamma\), which are estimated with error. The OJN model depends on analysts\' forecasts, which are on average optimistic. Both are best used as a consistency check across firms and time, not as a precise point estimate.','warn')
for k,v in {'A1':f'{a1:.2f}','A2':f'{a2:.2f}','V':f'{Voh:.1f}','XA1':f'{xa1:.1f}','R4':f'{r4*100:.1f}%','PCHK':f'{Pchk:.1f}','EAST':f'{easton*100:.1f}%'}.items(): body=body.replace('@'+k+'@',v)
body+='''<script src="/assets/mbd-charts.js?v=2"></script><script>MBD.bar(document.getElementById('ch-oj'),{labels:['g = 0%%','2%%','3%%','4%%','5%%'],series:[{name:'Implied cost of equity',color:'#118A5E',values:%s}],fmt:function(v){return v.toFixed(1)+'%%'},valueLabels:true});</script>'''%[round(x,2) for x in rs]
lesson('equity-analysis','07','equity-analysis-07-ohlson','The Ohlson Model and Forward Earnings Growth',
 'The Ohlson (1995) linear information dynamics model, the Ohlson-Juettner-Nauroth forward earnings growth model, and how to back out the implied cost of equity.',
 'How to turn the residual income identity into something you can estimate: the Ohlson model with persistence parameters, and the forward earnings growth model that uses analysts\' forecasts to price the market\'s expected return.',
 'Persistence is the parameter that decides what a unit of today\'s excess profit is worth.',
 [('ohlson','The Ohlson model'),('forward','Forward earnings growth'),('sensitivity','Sensitivity and a special case')],
 ['State the Ohlson linear information dynamics and the closed-form value.','Interpret the persistence parameters \\(\\omega\\) and \\(\\gamma\\).','Derive abnormal earnings growth and value a firm with the OJN model.','Back out an implied cost of equity from price and forecasts, and explain its sensitivity to long-run growth.'],
 body,
 ['Ohlson adds <strong>linear dynamics</strong> to residual income: value is book value plus multiples of current abnormal earnings and other information.','The persistence \\(\\omega\\) decides how much a unit of excess profit is worth.','The <strong>OJN model</strong> prices a share from forward earnings, dividends and long-run growth, and can be inverted for the <strong>implied cost of equity</strong>.','The implied return rises with assumed long-run growth. Always report the growth assumption.'],
 [('In the Ohlson model, what does \\(\\omega=0\\) mean?',['Abnormal earnings are permanent','Abnormal earnings vanish after one year','Book value is zero','The firm pays no dividends'],1,'With \\(\\omega=0\\) none of this year\'s abnormal earnings carries into next year.'),
  ('Holding price and earnings forecasts fixed, a higher assumed long-run growth rate in the OJN model gives…',['A lower implied cost of equity','The same implied cost of equity','A higher implied cost of equity','An undefined result'],2,'More growth is needed to justify the same price, so the discount rate that reconciles it is higher.'),
  ('What is the main practical weakness of OJN-style implied returns?',['They ignore dividends','They depend on analysts\' forecasts, which tend to be optimistic','They need a risk-free rate','They cannot be computed'],1,'The estimate inherits forecast bias, so it is best used comparatively.')],
 ('/courses/equity-analysis-06-forecasting.html','Forecasting and Business Environment Analysis'),('/courses/equity-analysis-08-discount-rate.html','The Discount Rate and Implied Cost of Equity Capital'))
print(rs,r4,Pchk,Voh)
