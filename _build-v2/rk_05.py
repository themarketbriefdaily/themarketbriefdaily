from lessonkit import *
import numpy as np
# LCR illustrative
hqla=120.0
out=[('Stable retail deposits',300,.05),('Less stable retail deposits',200,.10),('Operational corporate deposits',100,.25),('Non-operational corporate deposits',80,.40),('Financial institution deposits',40,1.00)]
outs=[(n,b,r,b*r) for n,b,r in out];tot_out=sum(o[3] for o in outs)
inflow=30*.5;inflow_cap=min(inflow,.75*tot_out);net=tot_out-inflow_cap;lcr=hqla/net*100
# runs
liq=20.0;long=80.0;hair=.75;runs=[10,20,30,40,60]
res=[]
for f in runs:
    need=f  # per 100
    if need<=liq: left=100-need; claims=100-f
    else:
        sold=(need-liq)/hair; left=long-sold; claims=100-f
    left=max(left,0);pay=min(1,left/claims) if claims>0 else 1
    res.append((f,left,claims,pay*100))
# NSFR illustrative
asf=950;rsf=900
rows=''.join(f'<tr><td>{n}</td><td>{b:,.0f}</td><td>{r*100:.0f}%</td><td>{o:.1f}</td></tr>' for n,b,r,o in outs)
rr=''.join(f'<tr><td>{f}%</td><td>{min(f,liq):.0f}</td><td>{max(0,(f-liq)/hair):.0f}</td><td>{l:.0f}</td><td>{c:.0f}</td><td>{p:.0f}%</td></tr>' for f,l,c,p in res)
body=r'''
<h2 id="two">Two kinds of liquidity risk</h2>
<p><strong>Liquidity risk</strong> has two faces, and a bank is exposed to both.</p>
<ul>
<li><strong>Funding liquidity risk</strong> is the risk that the bank cannot meet cash obligations as they fall due, because depositors withdraw or wholesale lenders will not roll over their funding.</li>
<li><strong>Market liquidity risk</strong> is the risk that an asset cannot be sold quickly without a significant discount. The two reinforce each other: to raise cash a bank sells assets, pushing prices down and damaging its own and others' balance sheets.</li>
</ul>
<p>A bank can be solvent and still fail from illiquidity, because its assets are long and its liabilities are short. Equally, doubt about solvency can cause the run that makes it illiquid.</p>
<h2 id="run">The logic of a run</h2>
<p>Take a bank with 100 of deposits repayable on demand, funded against 20 of cash and 80 of long-term loans that are worth 80 if held to maturity but fetch only 75 per cent of that if sold early. Compare what remains for depositors as the share \(f\) withdrawing grows.</p>
<div class="scroll"><table><thead><tr><th>Withdrawals</th><th>Cash used</th><th>Loans sold (face)</th><th>Assets left (value)</th><th>Deposits left</th><th>Paid to remaining depositors</th></tr></thead><tbody>@RR@</tbody></table></div>
<p>Up to 20% withdrawals the cash covers them and remaining depositors are paid in full. Beyond that, loans must be sold at a loss. Because each early withdrawal costs the bank more than it pays out (selling 1 of loans yields only 0.75), the remaining assets shrink faster than remaining claims, and those who wait are worth less than those who run. At 30% withdrawals the remaining depositors receive @P30@ cents on the pound, at 60% only @P60@. <strong>Running is individually rational even if the bank is sound.</strong> This is the insight of Diamond and Dybvig (1983): deposit contracts that provide liquidity create multiple outcomes, a good one in which few withdraw and a run equilibrium in which everyone does.</p>
<p>Deposit insurance and central bank lending are the standard remedies: insured depositors have no reason to run, and a lender of last resort can lend against good collateral without fire sales. Both add moral hazard, which is why regulation of liquidity accompanies them.</p>
<h2 id="lcr">The liquidity coverage ratio</h2>
<p>Basel III introduced two minimum standards. The <strong>liquidity coverage ratio (LCR)</strong> requires enough high-quality liquid assets (HQLA) to cover net cash outflows over a 30-day stress:</p>
''' + F('Liquidity coverage ratio',r'LCR=\frac{\text{HQLA}}{\text{Net cash outflows over 30 days}}\ \ge\ 100\%','Net outflows are stressed outflows minus stressed inflows, with inflows capped at 75% of outflows. HQLA are cash, central bank reserves and high-quality government bonds, with haircuts for lower-quality assets.') + EX('Compute an LCR','A bank holds HQLA of 120. Its deposits and run-off rates (illustrative, based on Basel categories) are shown below. Expected inflows from performing loans are 15 after the inflow rate. Find the LCR.',
r'''<div class="scroll"><table><thead><tr><th>Liability</th><th>Balance</th><th>Run-off</th><th>Outflow</th></tr></thead><tbody>@ROWS@<tr><td><strong>Total</strong></td><td></td><td></td><td><strong>@TOT@</strong></td></tr></tbody></table></div>
<p>Net outflows \(=@TOT@-@INF@=@NET@\) (inflows are within the 75% cap). \(LCR=120/@NET@=\) <strong>@LCR@%</strong>, just above the 100% minimum. A rise in run-off on non-operational corporate deposits from 40% to 50% would add 8 to outflows and push the ratio below 100%.''','LCR of @LCR@%, a thin margin over the minimum') + r'''
<p>The run-off rates encode the behaviour from the table above: stable insured retail deposits are assumed to leave slowly, while unsecured funding from other financial institutions is assumed to leave entirely.</p>
<h2 id="nsfr">The net stable funding ratio</h2>
<p>The LCR addresses a month. The <strong>net stable funding ratio (NSFR)</strong> addresses a year, and limits maturity transformation:</p>
''' + F('Net stable funding ratio',r'NSFR=\frac{\text{Available stable funding}}{\text{Required stable funding}}\ \ge\ 100\%','Long-term capital and stable deposits count heavily as available funding; illiquid loans and assets that would be hard to sell count heavily as required funding.') + r'''
<p>If available stable funding is 950 and required stable funding 900, the NSFR is @NSFR@%. Together the two ratios keep banks from funding long assets with short wholesale money, a pattern that precipitated several failures in 2007 to 2009.</p>
<h2 id="manage">Managing liquidity</h2>
<ul>
<li><strong>Diversify funding</strong> by source, tenor and currency, and avoid concentration in a few wholesale lenders.</li>
<li><strong>Hold a liquidity buffer</strong> of unencumbered HQLA, and know which assets can actually be monetised and how quickly (including at the central bank).</li>
<li><strong>Run liquidity stress tests</strong> for idiosyncratic, market-wide and combined shocks, with survival horizons.</li>
<li><strong>Maintain a contingency funding plan</strong> that sets triggers, actions and responsibilities before a crisis.</li>
<li><strong>Price liquidity internally</strong> through funds transfer pricing, so business lines pay for the liquidity they use.</li>
<li><strong>Monitor</strong> intraday liquidity, encumbrance, and early-warning indicators such as widening funding spreads and falling deposits.</li>
</ul>
'''
body=fill(body,{'RR':rr,'ROWS':rows,'TOT':f'{tot_out:.0f}','INF':f'{inflow_cap:.0f}','NET':f'{net:.0f}','LCR':f'{lcr:.0f}','P30':f'{res[2][3]:.0f}','P60':f'{res[4][3]:.0f}','NSFR':f'{asf/rsf*100:.0f}'})
body+=CHARTLIB
lesson('risk-management','05','rk-05-liquidity','Liability and Liquidity Management',
 'Funding and market liquidity risk, bank runs, the Basel III liquidity coverage and net stable funding ratios, and liquidity risk management.',
 'Why solvent banks fail from illiquidity: the logic of a run, the two Basel liquidity standards, and how banks manage funding and liquidity.',
 'A bank can be solvent and still fail. The cause is time.',
 [('two','Two kinds of liquidity risk'),('run','The logic of a run'),('lcr','The LCR'),('nsfr','The NSFR'),('manage','Managing liquidity')],
 ['Distinguish funding liquidity from market liquidity risk.','Explain why bank runs occur and how deposit insurance and lenders of last resort respond.','Compute an LCR and interpret an NSFR.','Describe the elements of liquidity risk management.'],
 body,
 ['Liquidity risk is <strong>funding</strong> (cannot pay) and <strong>market</strong> (cannot sell). They feed each other.','A run is <strong>individually rational</strong> even when the bank is sound, because early exit is worth more than late.','<strong>LCR</strong> covers a 30-day stress; <strong>NSFR</strong> covers a year. Both must be at least 100%.','Manage with diverse funding, a buffer, stress tests, a contingency plan and internal pricing.'],
 [('An LCR requires HQLA to cover…',['Total assets','Net cash outflows over 30 days','Equity','Loans over 5 years'],1,'The numerator is HQLA, the denominator net stressed cash outflows over 30 days.'),
  ('Why is it rational for a depositor to run on a sound but illiquid bank?',['They are irrational','Those who withdraw first are paid in full, those who wait may not be','Interest rates rise','Banks hold no assets'],1,'Early withdrawals force costly asset sales, so the remaining depositors can be paid less.'),
  ('Deposit insurance reduces run risk because…',['It raises asset values','Insured depositors have no reason to withdraw','It removes capital rules','It stops loans'],1,'If depositors are certain of repayment, there is no gain from being first.')],
 ('/courses/rk-04-market-risk.html','Market Risk'),('/courses/rk-06-capital-regulation.html','Capital Adequacy and Regulation'))
print(res,tot_out,net,lcr)
