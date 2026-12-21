from lessonkit import *
rf=.04;mrp=.05;bu=.8;DE=.5;t=.25;bL=bu*(1+(1-t)*DE)
raw=1.4;adj=2/3*raw+1/3
c_capm=rf+bL*mrp;c_raw=rf+raw*mrp;c_adj=rf+adj*mrp
ff=rf+bL*mrp+.3*.02+(-.1)*.03
kd=.05;wd=DE/(1+DE);we=1-wd;wacc=we*c_capm+wd*kd*(1-t)
iy=.035;ig=.045;ierp=iy+ig-rf
body=r'''
<h2 id="why">Why the discount rate matters</h2>
<p>Every model in this course ends in a discount rate. A small change in it moves value a lot: in a Gordon growth model, value is proportional to \(1/(r-g)\), so moving \(r\) from 9% to 10% with \(g=3\%\) cuts value by about 14%. The discount rate is also the input analysts are least able to observe. Cash flows can be checked against filings; the required return is an expectation held by investors, and has to be estimated.</p>
<p>Two distinct ideas are often confused. The <strong>required return</strong> is what investors need in order to hold the stock given its risk. The <strong>expected return</strong> is what they actually anticipate earning. In an efficient market they coincide. In practice there are three families of estimate: build the required return from a risk model (CAPM, factor models), take it from history, or infer it from today's price (implied cost of equity).</p>
<h2 id="capm">The CAPM and its inputs</h2>
''' + F('Capital asset pricing model',r'r_e=r_f+\beta\,(E[R_m]-r_f)') + r'''
<p>Three inputs, each with its own judgement:</p>
<ul>
<li><strong>The risk-free rate.</strong> Use a government yield matched in currency and maturity to the cash flows, typically the 10-year or longer. Using a short rate with long-lived cash flows understates the rate when the curve is upward sloping.</li>
<li><strong>The equity risk premium.</strong> Estimates range from about 3 to 6 per cent depending on method. Historical averages depend heavily on the sample period. Surveys and implied estimates track current conditions. Pick one, state it, and use it consistently across firms.</li>
<li><strong>Beta.</strong> The slope of the firm's returns on market returns. It is estimated by regression on 2 to 5 years of weekly or monthly returns, and the estimate has a standard error that is usually wide.</li>
</ul>
<h3>Cleaning beta</h3>
<p>A raw regression beta is noisy and tends to drift toward 1 over time. A common correction is the <strong>Blume adjustment</strong>, \(\beta_{adj}=\tfrac23\beta_{raw}+\tfrac13\). A better approach for a particular firm is to use betas from a set of comparable firms, remove the effect of their leverage to get an <strong>unlevered (asset) beta</strong>, average, and relever to the target firm's capital structure. With debt beta approximated as zero and a tax shield on debt, the Hamada relation is:</p>
''' + F('Relevering beta',r'\beta_L=\beta_U\Big[1+(1-\tau)\frac{D}{E}\Big]') + EX('From a comparable-firm beta to a WACC',
'Comparable firms give an unlevered beta of 0.80. The target has debt-to-equity of 0.5, a tax rate of 25%, and pre-tax cost of debt of 5%. The risk-free rate is 4% and the equity risk premium is 5%. Find the levered beta, cost of equity and WACC.',
r'''<p>\(\beta_L=0.80\times[1+0.75\times0.5]=\) <strong>@BL@</strong>. Cost of equity: \(4\%+@BL@\times5\%=\) <strong>@CE@</strong>.</p>
<p>With \(D/E=0.5\), debt is one third of capital and equity two thirds. WACC \(=\tfrac23\times@CE@+\tfrac13\times5\%\times(1-0.25)=\) <strong>@WACC@</strong>.''','Levered beta @BL@, cost of equity @CE@, WACC @WACC@')+r'''
<h2 id="factors">Factor models and the build-up approach</h2>
<p>The CAPM has a single priced factor. Empirically, small stocks, value stocks and others have earned returns that beta alone does not explain. The <strong>Fama-French three-factor model</strong> adds size (SMB) and value (HML) factors, and later versions add profitability and investment. The required return becomes the risk-free rate plus a sum of loadings times factor premia:</p>
''' + F('Three-factor required return',r'r_e=r_f+\beta_{M}\lambda_{M}+\beta_{S}\lambda_{S}+\beta_{H}\lambda_{H}','With a market premium of 5%, size premium of 2% and value premium of 3%, a firm with loadings 1.10, 0.30 and -0.10 has \(r_e=4+5.5+0.6-0.3=\) @FF@.') + r'''
<p>Factor premia are themselves uncertain and unstable, so more factors mean more estimation error even where fit improves. In practice the choice is a trade-off between theoretical completeness and robustness.</p>
<h2 id="implied">Implied cost of equity</h2>
<p>The alternative is to <em>infer</em> the discount rate from today's price. Take a valuation model, plug in forecasts, and solve for the rate that equates the model value with the price. Variants differ in the model and the forecasts used: the dividend discount model with analyst growth, residual income (Gebhardt, Lee and Swaminathan), and abnormal earnings growth (Lesson 7). The same idea applied to the whole market gives an <strong>implied equity risk premium</strong>:</p>
''' + EX('Implied risk premium for the market','An index has a total cash yield (dividends plus buybacks) of 3.5% and expected long-run growth of 4.5%. The risk-free rate is 4%.',
r'''<p>Implied required return \(=\) yield \(+\) growth \(=3.5\%+4.5\%=8.0\%\). The implied risk premium is \(8.0\%-4.0\%=\) <strong>@IERP@</strong>.''','Implied equity risk premium of @IERP@')+r'''
<h2 id="compare">Comparing estimates</h2>
<p>Different methods applied to the same firm give different answers, and that spread is itself information about how uncertain the discount rate is.</p>
<div class="chart"><h3>Cost of equity for one firm under five methods</h3><div class="csub">Illustrative. Risk-free 4%, market premium 5%. The implied estimate is from Lesson 7.</div><div id="ch-ce"></div></div>
<p>The range from about 9.5% to 11.9% is wide enough to change a buy into a sell. The responsible approach is to use a central estimate, show a sensitivity table around it, and state which parts of the rate are judgement.</p>
''' + CO('Practice','Keep the discount rate consistent with the cash flows. Nominal cash flows need a nominal rate; equity cash flows need a cost of equity; firm cash flows need a WACC. Do not change the rate to push a valuation toward a preferred answer. Change the forecasts if you have a view on the business.','warn')
for k,v in {'BL':f'{bL:.2f}','CE':f'{c_capm*100:.1f}%','WACC':f'{wacc*100:.2f}%','FF':f'{ff*100:.1f}%','IERP':f'{ierp*100:.1f}%'}.items(): body=body.replace('@'+k+'@',v)
vals=[round(c_capm*100,1),round(ff*100,1),round(c_adj*100,1),round(c_raw*100,1),11.9]
body+='''<script src="/assets/mbd-charts.js?v=2"></script><script>MBD.bar(document.getElementById('ch-ce'),{labels:['CAPM relevered','Three-factor','CAPM Blume-adjusted','CAPM raw beta','Implied (OJN)'],series:[{name:'Cost of equity',color:'#118A5E',values:%s}],fmt:function(v){return v.toFixed(1)+'%%'},valueLabels:true});</script>'''%vals
lesson('equity-analysis','08','equity-analysis-08-discount-rate','The Discount Rate and Implied Cost of Equity Capital',
 'Estimating the cost of equity: CAPM inputs, beta adjustment and relevering, factor models, implied cost of equity, and the implied equity risk premium.',
 'The discount rate is the input valuation is most sensitive to and least able to observe. This lesson covers the CAPM inputs, cleaning and relevering beta, factor models, and inferring the rate from price.',
 'A model is only as good as the rate you discount at, and that rate is an estimate with a wide error bar.',
 [('why','Why the discount rate matters'),('capm','The CAPM and its inputs'),('factors','Factor models'),('implied','Implied cost of equity'),('compare','Comparing estimates')],
 ['Distinguish required from expected returns and list the main estimation approaches.','Estimate beta, adjust it, and unlever and relever with the Hamada relation.','Build a cost of equity with the CAPM and a multifactor model and compute a WACC.','Infer an implied cost of equity and an implied equity risk premium.','Explain why estimates disagree and how to present the uncertainty.'],
 body,
 ['Value is highly sensitive to the discount rate, and the rate is <strong>estimated, not observed</strong>.','Use <strong>comparable-firm betas</strong>, unlevered and relevered to the target\'s capital structure, rather than one noisy regression.','Factor models add explanatory power but also <strong>estimation error</strong>.','<strong>Implied</strong> costs of equity infer the rate from price, and inherit forecast bias.','Report a central estimate with a sensitivity range, and keep rates consistent with the cash flows.'],
 [('A firm with unlevered beta 0.8, D/E 0.5 and tax 25% has a levered beta of…',['0.80','0.90','1.10','1.30'],2,'\\(0.8\\times[1+0.75\\times0.5]=1.10\\).'),
  ('Why use comparable-firm betas instead of the firm\'s own regression beta?',['They are always larger','Single-firm betas are noisy, and comparables average out the error','Regression is not allowed','Comparable betas ignore leverage'],1,'A single regression has a wide standard error. Averaging unlevered betas of peers reduces it.'),
  ('The implied risk premium uses…',['Historical returns only','The market price, expected cash yield and growth, and the risk-free rate','The firm\'s beta','The tax rate'],1,'It solves for the return that equates today\'s index price with expected cash flows, then subtracts the risk-free rate.')],
 ('/courses/equity-analysis-07-ohlson.html','The Ohlson Model and Forward Earnings Growth'),('/courses/equity-analysis-09-multiples.html','Fundamental Valuation and Market Multiples'))
print(bL,c_capm,wacc,ff,ierp,c_adj,c_raw)
