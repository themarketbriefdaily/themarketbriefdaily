from lessonkit import *
A=1000.0
# bank: equity ratio 8%, ROA 0.9%
E0=80.0;ROA=.009;ROE=ROA*A/E0
# loss scenarios as % of assets
losses=[.5,1,2,4,8]
eq_left=[(E0-A*l/100)/E0*100 for l in losses]
lev=A/E0
body=r'''
<h2 id="role">What financial institutions do</h2>
<p>Banks, insurers, asset managers and other financial institutions (FIs) are in the business of taking on risk and being paid for it. A bank takes deposits and lends them out, transforming short-term liabilities into longer-term assets, small deposits into large loans, and safe claims into risky ones. Three functions explain most of what follows:</p>
<ul>
<li><strong>Intermediation.</strong> Matching savers and borrowers who would find it costly to find each other.</li>
<li><strong>Maturity and liquidity transformation.</strong> Funding long, illiquid loans with short, liquid deposits. It earns the term premium and creates the liquidity risk.</li>
<li><strong>Risk transformation and monitoring.</strong> Pooling, diversifying and screening borrowers, and holding the residual risk.</li>
</ul>
<p>Risk is therefore not a by-product of banking. It is the product. The task of risk management is not to eliminate it but to make sure the firm is paid for the risks it takes, understands the ones it is taking, and cannot be destroyed by any one of them.</p>
<h2 id="leverage">Leverage: why FIs are fragile</h2>
<p>A distinctive feature of FIs is high leverage. A typical bank funds around 90 to 95 per cent of its assets with debt, mostly deposits. Leverage magnifies returns on equity, and equally magnifies losses.</p>
''' + F('Return on equity and leverage',r'ROE=ROA\times\frac{\text{Assets}}{\text{Equity}}','The equity multiplier is the leverage ratio. A thin equity base turns a small return on assets into a respectable return on equity, and a small loss into a large one.') + EX('A thin cushion','A bank has assets of 1,000 and equity of 80 (8% of assets), and earns a return on assets of 0.9%. What is its return on equity? How much of its equity is left after asset losses of 0.5%, 2% and 8% of assets?',
r'''<p>Leverage is \(1{,}000/80=@LEV@\) times, so \(ROE=0.9\%\times@LEV@=\) <strong>@ROE@%</strong>.</p>
<p>A loss of 0.5% of assets (5) takes equity from 80 to 75, leaving @E05@% of it. A 2% loss (20) leaves @E2@%. An 8% loss (80) <strong>exhausts</strong> equity entirely: the bank is insolvent.''','A loss of 8% of assets wipes out all the equity') + CHART('ch-eq','Equity remaining after asset losses','Bank with assets of 1,000 and equity of 80. Per cent of equity left.') + r'''
<p>This asymmetry, a modest profit on the upside and total loss on the downside, is why FIs are subject to far more regulation than ordinary firms, and why their failures spread. Depositors cannot easily judge a bank's solvency, so doubt about one bank can cause withdrawals from others (contagion), and the failure of an institution that is a counterparty to many others damages the system (<strong>systemic risk</strong>).</p>
<h2 id="taxonomy">The main risks</h2>
<div class="scroll"><table><thead><tr><th>Risk</th><th>Definition</th><th>Where it shows up</th></tr></thead><tbody>
<tr><td>Credit</td><td>Counterparty fails to pay as promised</td><td>Loans, bonds, derivatives</td></tr>
<tr><td>Interest rate</td><td>Rate changes alter earnings or value</td><td>Banking book mismatch of repricing</td></tr>
<tr><td>Market</td><td>Price moves cause losses on traded positions</td><td>Trading book</td></tr>
<tr><td>Liquidity</td><td>Cannot meet obligations when due, or cannot sell without loss</td><td>Funding, bank runs</td></tr>
<tr><td>Off-balance-sheet</td><td>Contingent exposures that become real</td><td>Commitments, guarantees, derivatives</td></tr>
<tr><td>Operational</td><td>Failure of people, process, systems or external events</td><td>Fraud, outages, conduct</td></tr>
<tr><td>Sovereign and country</td><td>Government or country-level default or transfer restriction</td><td>Cross-border lending</td></tr>
<tr><td>Climate and technology</td><td>Physical and transition effects; cyber and model failure</td><td>Lesson 9</td></tr></tbody></table></div>
<p>The risks interact. A rise in interest rates can reduce the value of securities (market risk), strain borrowers (credit risk), and prompt depositors to move funds (liquidity risk) all at once. Lesson 8 covers how to combine them.</p>
<h2 id="process">The risk management process</h2>
<ol>
<li><strong>Identify</strong> the risks the business creates, including new products and emerging risks.</li>
<li><strong>Measure</strong> them with consistent metrics: expected loss, value at risk, duration gap, liquidity ratios.</li>
<li><strong>Set appetite and limits.</strong> The board states how much risk it is willing to take, and limits cascade to desks and portfolios.</li>
<li><strong>Control and mitigate</strong> through diversification, collateral, hedging, insurance, pricing and capital.</li>
<li><strong>Monitor and report</strong> independently, with escalation when limits are breached.</li>
</ol>
<p>Governance is organised as <strong>three lines of defence</strong>: the business owns its risks (first line), an independent risk function sets standards and challenges (second line), and internal audit gives independent assurance to the board (third line).</p>
<h2 id="regulation">Why regulation exists</h2>
<p>Private incentives for risk-taking diverge from social ones. Deposit insurance and the expectation of rescue encourage risk-taking (moral hazard), while the costs of failure fall on others. Regulation sets minimum <strong>capital</strong> (to absorb losses), <strong>liquidity</strong> (to survive stress) and <strong>supervision</strong>. The international framework is the series of Basel Accords, covered in Lesson 6. The aim is not to prevent all failure, but to make failure orderly and inexpensive for everyone but shareholders and creditors.</p>
'''
body=fill(body,{'LEV':f'{lev:.1f}','ROE':f'{ROE*100:.1f}','E05':f'{eq_left[0]:.0f}','E2':f'{eq_left[2]:.0f}'})
body+=CHARTLIB+BARJS('ch-eq',[f'{l}% loss' for l in losses],[max(v,0) for v in eq_left],"v.toFixed(0)+'%'",colors=['#118A5E','#118A5E','#C28A2C','#C28A2C','#0E3B30'])
lesson('risk-management','01','rk-01-introduction','Introduction to FI Risk Management',
 'What financial institutions do, why leverage makes them fragile, the main categories of risk, the risk management process and the reasons for regulation.',
 'The business of a financial institution is taking risk. This lesson sets out the functions of FIs, the leverage that magnifies losses, the risk taxonomy used in the rest of the course, and the governance framework.',
 'Risk is not a by-product of banking. It is the product.',
 [('role','What FIs do'),('leverage','Leverage'),('taxonomy','The main risks'),('process','The process'),('regulation','Why regulation exists')],
 ['Describe the intermediation and transformation functions of financial institutions.','Show how leverage magnifies returns and losses.','List the principal categories of risk and how they interact.','Describe the risk management process and the three lines of defence.','Explain the rationale for prudential regulation.'],
 body,
 ['FIs <strong>transform</strong> maturity, liquidity and risk. That is how they earn and where the risk comes from.','High <strong>leverage</strong> makes equity thin: an 8% asset loss can erase an 8%-capitalised bank.','Risks <strong>interact</strong> and rise together in stress.','Risk management is a cycle: identify, measure, set limits, mitigate, monitor, with independent challenge.','Regulation addresses <strong>moral hazard and systemic risk</strong> through capital, liquidity and supervision.'],
 [('A bank with 10x leverage earns a 1% return on assets. Its return on equity is…',['1%','5%','10%','100%'],2,'ROE = ROA × leverage = 1% × 10 = 10%.'),
  ('Which function creates liquidity risk?',['Pooling many borrowers','Funding long loans with short-term deposits','Screening borrowers','Setting limits'],1,'Maturity transformation means liabilities can be withdrawn before assets mature.'),
  ('In the three lines of defence, independent challenge by the risk function is the…',['First line','Second line','Third line','Regulator'],1,'The first line owns risk, the second oversees and challenges, the third audits.')],
 ('/courses/risk-management.html','Course overview'),('/courses/rk-02-credit-risk.html','Credit Risk'))
