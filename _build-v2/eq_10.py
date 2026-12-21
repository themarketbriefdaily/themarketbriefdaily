from lessonkit import *
v1=2*1.04/(.09-.04); v2=50*(.14-.04)/(.10-.04)
body=r'''
<h2 id="sheet">Formula sheet</h2>
<div class="scroll"><table><thead><tr><th>Topic</th><th>Result</th></tr></thead><tbody>
<tr><td>Clean surplus</td><td>\(B_t=B_{t-1}+NI_t-D_t\)</td></tr>
<tr><td>Dividend discount</td><td>\(V_0=\sum D_t/(1+r)^t\)</td></tr>
<tr><td>Gordon growth</td><td>\(V_0=D_1/(r-g)\)</td></tr>
<tr><td>Residual income</td><td>\(V_0=B_0+\sum (NI_t-rB_{t-1})/(1+r)^t\)</td></tr>
<tr><td>Steady-state RI value</td><td>\(V_0=B_0\,(ROE-g)/(r-g)\)</td></tr>
<tr><td>Abnormal earnings growth</td><td>\(V_0=\dfrac{eps_1}{r}+\sum_{t\ge2}\dfrac{AEG_t}{r(1+r)^{t-1}}\)</td></tr>
<tr><td>Free cash flow to the firm</td><td>\(FCFF=NOPAT-\Delta IC\)</td></tr>
<tr><td>WACC</td><td>\(\frac{E}{V}r_e+\frac{D}{V}r_d(1-\tau)\)</td></tr>
<tr><td>Hamada</td><td>\(\beta_L=\beta_U[1+(1-\tau)D/E]\)</td></tr>
<tr><td>Ohlson</td><td>\(V=B+\frac{\omega}{R-\omega}x^a+\frac{R}{(R-\omega)(R-\gamma)}\nu\)</td></tr>
<tr><td>OJN implied return</td><td>\(r=A+\sqrt{A^2+\frac{eps_1}{P_0}(g_2-g)}\)</td></tr>
<tr><td>Justified P/E, P/B</td><td>\(\frac{1-b}{r-g}\), \(\frac{ROE-g}{r-g}\)</td></tr>
<tr><td>Sustainable growth</td><td>\(g=b\times ROE\)</td></tr>
</tbody></table></div>
<h2 id="choose">Which model to use</h2>
<ul>
<li><strong>Stable, dividend-paying firm, payout is the policy:</strong> DDM or FCFE.</li>
<li><strong>Firm with volatile or negative free cash flow because of heavy investment:</strong> RI or AEG, which rely less on cash flow timing.</li>
<li><strong>Firm whose capital structure will change:</strong> FCFF with WACC, or APV if debt policy is explicit.</li>
<li><strong>Bank or insurer:</strong> RI or P/B-based, since book value is close to fair value and cash flows are hard to define.</li>
<li><strong>Cross-checking or screening many firms:</strong> multiples, interpreted through their justified form.</li>
</ul>
<p>Whichever you pick, run a second method as a check (Lesson 5).</p>
<h2 id="errors">Common errors</h2>
<ul>
<li>Discounting equity cash flows at WACC, or firm cash flows at the cost of equity.</li>
<li>Mixing nominal cash flows with real discount rates.</li>
<li>Allowing terminal growth above long-run nominal GDP growth, or a terminal value above 75% of total value without justification.</li>
<li>Forgetting that growth requires investment, so that growth and payout are set independently.</li>
<li>Letting book value and earnings violate clean surplus (dirty-surplus items ignored).</li>
<li>Using the arithmetic mean of skewed multiples, or comparing multiples across different leverage or accounting regimes.</li>
<li>Treating a point estimate of the discount rate as exact.</li>
</ul>
<h2 id="problems">Mixed problems</h2>
''' + EX('Problem 1: Gordon growth','A firm paid a dividend of 2.00 and dividends are expected to grow at 4% for ever. The required return is 9%. Value the share.','<p>\\(V_0=2.00\\times1.04/(0.09-0.04)=\\) <strong>@V1@</strong>.</p>','Value per share of @V1@',tag='Problem') + EX('Problem 2: Residual income in steady state','Book value per share is 50, ROE is 14% and expected to hold, growth is 4% and the cost of equity is 10%. Value the share and state the implied price-to-book.','<p>\\(V_0=50\\times(0.14-0.04)/(0.10-0.04)=\\) <strong>@V2@</strong>. P/B \\(=@PB@\\).</p><p>The result exceeds book because ROE (14%) is above the cost of equity (10%).','Value of @V2@, a P/B of @PB@',tag='Problem') + EX('Problem 3: Diagnose a disagreement','An analyst values a firm at 120 with the DDM and 95 with RI. Both use \\(r=9\\%\\). List the first three things you would check.','<p>1) Do the forecasts satisfy clean surplus? 2) Is the terminal growth the same in both? 3) Are dividends consistent with the reinvestment needed for the growth assumed? If these hold, look for a different payout assumption or a dirty-surplus item in the RI inputs.','Gap traced to assumptions, not to the models',tag='Problem')+r'''
<h2 id="map">How the course fits together</h2>
<p>Lessons 1 to 4 established what value is and gave four models. Lesson 5 showed they are one. Lesson 6 turned strategy into forecasts. Lesson 7 made residual income estimable. Lesson 8 supplied the discount rate. Lesson 9 compressed all of it into multiples. The process for any real valuation is the same: understand the business, forecast consistently, choose and justify a discount rate, value with at least two methods, then compare with price and ask what the market is assuming that you are not.</p>
'''
body=body.replace('@V1@',f'{v1:.1f}').replace('@V2@',f'{v2:.1f}').replace('@PB@',f'{v2/50:.1f}x')
lesson('equity-analysis','10','equity-analysis-10-revision','Revision',
 'Equity Analysis revision: formula sheet, choosing a model, common errors, mixed problems and a self-test.',
 'A consolidated formula sheet, a guide to choosing a model, the errors that recur in practice, worked problems and a self-test covering the whole course.',
 'If you can explain why each formula follows from the last, you can rebuild any of them under pressure.',
 [('sheet','Formula sheet'),('choose','Which model to use'),('errors','Common errors'),('problems','Mixed problems'),('map','How the course fits together')],
 ['Recall the key formulas of the course and how they connect.','Choose a valuation model to fit a firm.','Avoid the common errors in discount rates, terminal values and consistency.','Solve mixed valuation problems.'],
 body,
 ['All models are <strong>one present-value identity</strong>; differences come from assumptions.','Forecast <strong>consistently</strong>, discount at a rate matched to the cash flow, and justify the terminal value.','Value with <strong>two methods</strong> and reconcile before comparing with price.','Read multiples as <strong>compressed fundamentals</strong>.'],
 [('Which pairing is correct?',['FCFF with the cost of equity','FCFE with the cost of equity','Dividends with WACC','Residual income with WACC'],1,'Equity cash flows are discounted at the cost of equity; firm cash flows at WACC.'),
  ('Terminal value is 90% of the DDM value. The best response is to…',['Raise terminal growth','Cross-check with RI or AEG and test sensitivity to the terminal assumption','Ignore it','Use a longer explicit period only'],1,'High terminal share means high sensitivity. A model with value more in observable numbers is a useful check.'),
  ('A firm\'s ROE equals its cost of equity. Its justified P/B is…',['0.5','1.0','Depends on growth','2.0'],1,'\\(P/B=(ROE-g)/(r-g)=1\\) when \\(ROE=r\\), whatever the growth.'),
  ('Dirty-surplus items matter because they…',['Change the discount rate','Break the link between earnings and book value, so models disagree','Are always zero','Only affect taxes'],1,'They change equity without passing through earnings, violating clean surplus.'),
  ('Raising the assumed long-run growth rate in an OJN model, with price fixed, changes the implied cost of equity by…',['Lowering it','Leaving it unchanged','Raising it','Making it negative'],2,'More growth must be offset by a higher discount rate to match the same price.')],
 ('/courses/equity-analysis-09-multiples.html','Fundamental Valuation and Market Multiples'),None)
