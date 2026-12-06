from lessonkit import *
# commitments
commit=100;ccf=.4;ead=commit*ccf;rw=1.0;rwa=ead*rw;cap=rwa*.08
# netting
trades=[8,-5,3];gross=sum(max(t,0) for t in trades);net=max(sum(trades),0)
# securitisation waterfall
pool=100;tr=[('Equity (first loss)',5),('Mezzanine',10),('Senior',85)]
loss_levels=[2,6,12,20]
def alloc(L):
    out=[];rem=L
    for n,sz in tr:
        l=min(rem,sz);out.append(l/sz*100);rem-=l
    return out
al={L:alloc(L) for L in loss_levels}
rows=''.join(f'<tr><td>{L}%</td>'+''.join(f'<td>{v:.0f}%</td>' for v in al[L])+'</tr>' for L in loss_levels)
# CVA rough: unilateral CVA = LGD * PD * EE
EE=6.0;PD=.02;LGD=.6;cva=LGD*PD*EE
body=r'''
<h2 id="what">What is off the balance sheet</h2>
<p>Many of a bank's obligations do not appear as assets or liabilities on its balance sheet but can turn into them. <strong>Off-balance-sheet (OBS) exposures</strong> are contingent: they depend on an event or a counterparty's choice. They generate fee income, and sometimes large losses. The main categories are:</p>
<ul>
<li><strong>Loan commitments and credit lines</strong>, undrawn facilities that the borrower can draw on, often when in distress.</li>
<li><strong>Guarantees and standby letters of credit</strong>, promises to pay if a customer defaults on an obligation to a third party.</li>
<li><strong>Derivatives</strong>: swaps, forwards and options, whose value changes sign and size over time.</li>
<li><strong>Securitisation and special purpose vehicles</strong>, where credit risk is moved off the balance sheet but support is often implied.</li>
<li><strong>Trade finance and underwriting commitments.</strong></li>
</ul>
<p>Their danger is that risk is hidden or understated. In the 2007 to 2009 crisis, banks that had moved assets into off-balance-sheet conduits found themselves obliged, legally or reputationally, to take them back.</p>
<h2 id="commit">Commitments and guarantees: credit conversion factors</h2>
<p>To measure the exposure from an undrawn commitment, regulation converts the off-balance-sheet amount into an on-balance-sheet equivalent using a <strong>credit conversion factor (CCF)</strong>. The exposure is then risk-weighted as if it were a loan:</p>
''' + F('Exposure from an OBS item',r'EAD=\text{Notional}\times CCF,\qquad RWA=EAD\times RW','Under the Basel standardised approach, commitments that can be cancelled unconditionally attract a low CCF (10%), most other commitments about 40%, and direct credit substitutes such as guarantees and standby letters of credit 100%.') + EX('Capital for a credit line','A bank grants a corporate a committed, undrawn credit line of 100. The CCF is 40% and the borrower\'s risk weight is 100%. What capital does it need at an 8% requirement?',
r'''<p>\(EAD=100\times0.40=@EAD@\). \(RWA=@EAD@\times100\%=@RWA@\). Capital \(=8\%\times@RWA@=\) <strong>@CAP@</strong>.</p>
<p>Capital is held for expected drawings only. But borrowers tend to draw more as they get closer to default: for exposures that do default, the realised EAD is usually well above the average. Banks using internal models therefore estimate EAD from observed drawings at default.''','Capital of @CAP@ against an undrawn line of 100') + r'''
<h2 id="ccr">Derivatives and counterparty credit risk</h2>
<p>A derivative contract can be an asset or a liability depending on market moves. <strong>Counterparty credit risk (CCR)</strong> is the risk that the counterparty defaults while the contract has positive value to the bank. Unlike a loan, the exposure is uncertain: it is the cost of replacing the contract, if positive. It has two parts: <strong>current exposure</strong> (today's mark-to-market, if positive) and <strong>potential future exposure</strong> (how much it could grow).</p>
<p>The chief mitigants are <strong>netting</strong>, <strong>collateral</strong> and <strong>central clearing</strong>.</p>
''' + EX('The value of netting','A bank has three derivative trades with one counterparty, with market values of +8, -5 and +3. What is its exposure if the counterparty defaults, with and without a legally enforceable netting agreement?',
r'''<p>Without netting, the bank must pay what it owes on the -5 trade but only gets a claim on the estate for the positive trades: exposure \(8+3=\) <strong>@GROSS@</strong>. With close-out netting, positions are offset: \(8-5+3=\) <strong>@NET@</strong>. Netting cuts the exposure by @RED@%.''','Netting reduces exposure from @GROSS@ to @NET@') + r'''
<p>Netting depends on its legal enforceability in each jurisdiction, which banks verify through legal opinions on the ISDA master agreement. <strong>Collateral</strong> (variation margin exchanged daily) reduces current exposure, and <strong>central counterparties</strong> (CCPs) interpose a clearing house that guarantees trades and imposes margin and default-fund requirements. CCPs reduce bilateral risk but concentrate it, so they are themselves systemically important.</p>
<p>The market price of counterparty risk is the <strong>credit valuation adjustment (CVA)</strong>: the difference between the risk-free value of the portfolio and its value allowing for default. In a simple form, \(CVA\approx LGD\times PD\times EE\). With an expected positive exposure of @EE@, a PD of 2% and LGD of 60%, CVA is about <strong>@CVA@</strong>. CVA is itself volatile, so banks hedge it, and regulation adds capital for CVA risk. <strong>Wrong-way risk</strong> arises when exposure rises as the counterparty's credit quality falls, for example, buying protection from an insurer that is exposed to the same event.</p>
<h2 id="sec">Securitisation</h2>
<p><strong>Securitisation</strong> pools loans (mortgages, auto loans, credit cards, corporate loans) and sells claims on the cash flows in <strong>tranches</strong> of different seniority. Losses hit the most junior tranche first. This allows risk to be transferred and funding raised, and creates tranches with very different risk. Consider a pool of 100 split into equity (5), mezzanine (10) and senior (85):</p>
<div class="scroll"><table><thead><tr><th>Pool loss</th><th>Equity tranche lost</th><th>Mezzanine lost</th><th>Senior lost</th></tr></thead><tbody>@ROWS@</tbody></table></div>
''' + CHART('ch-sec','Share of each tranche lost as pool losses rise','Pool of 100. Tranches of 5, 10 and 85.') + r'''
<p>The senior tranche is untouched until losses exceed 15%, so it is rated AAA. The equity tranche is wiped out at a 5% pool loss, and the mezzanine at 15%. The critical point is the dependence on <strong>default correlation</strong>. If defaults are independent, large pool losses are very unlikely and the senior tranche is very safe. If they are strongly correlated, as they were when house prices fell together across regions, the entire structure is hit at once. Rating agency models underestimated that correlation, which is why highly-rated mortgage tranches lost value in 2007 to 2008.</p>
<p>For the originating bank there are further risks: <strong>implicit support</strong> for vehicles it sponsors; <strong>retention</strong> rules (since the crisis, originators must keep a share of the risk, 5% in the EU and UK); and <strong>model risk</strong> in the valuation of tranches. Securitisation exposures are subject to dedicated, higher capital rules.</p>
<h2 id="manage">Managing OBS risk</h2>
<ul>
<li><strong>Aggregate</strong> OBS exposures with on-balance-sheet exposures to a counterparty, at the potential exposure measure, under single limits.</li>
<li><strong>Disclose</strong> and capitalise contingent exposures. Under accounting rules (IFRS 9, IFRS 10) a bank must consolidate vehicles it controls, and recognise expected credit losses on commitments and guarantees.</li>
<li><strong>Stress</strong> the draw-down of commitments, collateral calls and margin in stressed markets together with funding conditions (Lesson 5).</li>
<li><strong>Test</strong> the legal enforceability of netting, collateral and risk transfer.</li>
</ul>
'''
body=fill(body,{'EAD':f'{ead:.0f}','RWA':f'{rwa:.0f}','CAP':f'{cap:.1f}','GROSS':str(gross),'NET':str(net),'RED':f'{(1-net/gross)*100:.0f}','EE':f'{EE:.0f}','CVA':f'{cva:.2f}','ROWS':rows})
body+=CHARTLIB+LINEJS('ch-sec',[0,2,5,8,10,12,15,18,20],[(n,c,[alloc(L)[i] for L in [0,2,5,8,10,12,15,18,20]]) for i,(n,c) in enumerate([('Equity','#C28A2C'),('Mezzanine','#118A5E'),('Senior','#0E3B30')])],"v.toFixed(0)+'%'",'Pool loss (% of pool)')
lesson('risk-management','07','rk-07-off-balance-sheet','Off-Balance-Sheet Risk',
 'Loan commitments and guarantees, credit conversion factors, derivatives and counterparty credit risk, netting, CVA, and securitisation tranching.',
 'Contingent exposures that become real in a crisis: how they are measured, how counterparty risk on derivatives works, and how securitisation reallocates and sometimes hides risk.',
 'What is off the balance sheet today can be on it tomorrow.',
 [('what','What is off the balance sheet'),('commit','Commitments and guarantees'),('ccr','Derivatives and CCR'),('sec','Securitisation'),('manage','Managing OBS risk')],
 ['Identify the main off-balance-sheet exposures.','Apply credit conversion factors to commitments and guarantees.','Explain counterparty credit risk, netting, collateral, CCPs and CVA.','Describe how tranching allocates losses and why correlation matters.','Outline how OBS risk is managed and disclosed.'],
 body,
 ['OBS exposures are <strong>contingent</strong>: they convert into on-balance-sheet risk when conditions turn.','A <strong>CCF</strong> converts commitments and guarantees into an equivalent exposure for capital.','<strong>Counterparty risk</strong> on derivatives is uncertain in size. Netting, collateral and central clearing reduce it. CVA prices it.','<strong>Tranching</strong> moves losses to junior tranches. Senior tranche safety depends on <strong>default correlation</strong>.','Risk that is moved off the books often <strong>comes back</strong> through support, reputation or accounting rules.'],
 [('A 200 commitment has a CCF of 40% and a 50% risk weight. RWA is…',['40','80','100','200'],0,'EAD = 80, RWA = 80 × 50% = 40.'),
  ('Close-out netting of +10 and -4 trades gives exposure of…',['14','10','6','4'],2,'The netted exposure is 10 − 4 = 6, compared with 10 without netting.'),
  ('In a securitisation, losses hit first the…',['Senior tranche','Mezzanine tranche','Equity (first-loss) tranche','All tranches equally'],2,'The equity tranche is subordinated and absorbs losses first.')],
 ('/courses/rk-06-capital-regulation.html','Capital Adequacy and Regulation'),('/courses/rk-08-integrated-risk.html','Integrated Risk Management'))
print(cva,al)
