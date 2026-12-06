from pathlib import Path
import json, shutil, subprocess
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_LEFT
ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
RESULTS=json.loads((OUT/'results.json').read_text(encoding='utf-8'))
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='TitleKW',fontName='Helvetica',fontSize=28,leading=32,textColor=HexColor('#172536'),spaceAfter=18))
styles.add(ParagraphStyle(name='Deck',fontName='Helvetica',fontSize=12,leading=18,textColor=HexColor('#536677'),spaceAfter=16))
styles.add(ParagraphStyle(name='Copy',fontName='Helvetica',fontSize=10,leading=15,textColor=HexColor('#283647'),spaceAfter=10))
styles.add(ParagraphStyle(name='SectionKW',fontName='Helvetica-Bold',fontSize=12,leading=17,textColor=HexColor('#172536'),spaceBefore=14,spaceAfter=8))
def p(s,style='Copy'):return Paragraph(s,styles[style])
def table(rows,widths=[290,180]):
 t=Table([[p(str(c)) for c in r]for r in rows],colWidths=widths,hAlign='LEFT')
 t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),HexColor('#edf2f5')),('LINEBELOW',(0,0),(-1,0),.7,HexColor('#243c53')),('LINEBELOW',(0,1),(-1,-1),.3,HexColor('#d6dfe6')),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),10),('RIGHTPADDING',(0,0),(-1,-1),10),('TOPPADDING',(0,0),(-1,-1),8),('BOTTOMPADDING',(0,0),(-1,-1),2)]));return t
def footer(c,d):
 c.setStrokeColor(HexColor('#cbd5df'));c.line(54,47,541,47);c.setFont('Helvetica',8);c.setFillColor(HexColor('#637487'));c.drawString(54,32,'KARLO WEEKS / PORTFOLIO CASE STUDY / 1 NOVEMBER 2026');c.drawRightString(541,32,str(d.page))
def build(name,story):
 doc=SimpleDocTemplate(str(OUT/name),pagesize=(595,842),rightMargin=54,leftMargin=54,topMargin=54,bottomMargin=64,title=name.replace('-',' ').replace('.pdf',''),author='The Market Brief Daily - portfolio research, AI-assisted')
 doc.build(story,onFirstPage=footer,onLaterPages=footer)
source=RESULTS['source']
build('shell-energy-valuation-note.pdf',[
 p('ENERGY / OPERATING VALUATION EXERCISE','Deck'),p('Shell\nEnergy valuation case'.replace('\n','<br/>'),'TitleKW'),
 p('A five-year normalised operating DCF, anchored to FY2025 disclosures. Explicit commodity-price and reinvestment assumptions; not a current share-price target.','Deck'),
 table([['Base-case output','Illustrative model result'],['Operating enterprise value',f"USD {RESULTS['dcf']['ev']/1000:,.1f}bn"],['Terminal value / EV',f"{RESULTS['dcf']['terminalShare']:.1%}"],['WACC / perpetual growth','9.0% / 0.0% (assumptions)']]),
 p('Investment question','SectionKW'),p('How sensitive is the value of an integrated energy business to a normalised commodity environment and the capital spending needed to sustain cash generation? The case prioritises reinvestment and cyclical risk over mechanically extrapolating revenue.'),
 p('Historical anchor','SectionKW'),p('Shell reports 2025 revenue of USD 266,886m and income before taxation of USD 29,756m. Adding interest expense and removing interest/other income and JV/associate earnings gives a derived operating EBIT proxy of USD 27,582m. Reported DD&amp;A of USD 25,299m less net impairments of USD 3,133m gives USD 22,166m. These are transparent analytical bridges, not company-defined Adjusted Earnings. [1]'),
 p('Base-case interpretation','SectionKW'),p('With assumed reference prices of USD 70/bbl Brent and USD 12/MMBtu TTF, the model generates USD 183.9bn of illustrative operating value. Terminal cash flow accounts for 65.5% of that value. This is not a full valuation of Shell: separate JV value, asset-life depletion, decommissioning, lease adjustments and the equity bridge are outside scope.'),
 p('Evidence status','SectionKW'),p('New AI-assisted portfolio learning exercise, November 2026. Forecast prices, commodity sensitivities, normalised profit and reinvestment are assumptions. No real investment mandate, completed deal or historical recommendation is represented.'),
 PageBreak(),p('Drivers, risks & validation','TitleKW'),
 table([['Operating driver','Illustrative assumption'],['Reference Brent / TTF','USD 70/bbl / USD 12/MMBtu'],['Normalised EBIT / DD&A','USD 28bn / USD 22.166bn in year one'],['Annual capex / working-capital outflow','USD 23bn / USD 0.5bn in year one'],['EBIT, DD&A and capex uplift','1% annually; price effects added separately'],['Tax / WACC / terminal growth','38% of positive EBIT / 9% / 0%'],['Pre-tax EBIT sensitivity (assumed)','USD 250m per USD 1 Brent; USD 500m per USD 1 TTF']]),
 p('Mechanics','SectionKW'),p('Each forecast year has editable Brent and TTF prices. The difference from reference prices is multiplied by an assumed EBIT sensitivity and added to normalised operating earnings. FCFF = EBIT less cash tax + DD&amp;A - capex - working-capital outflow. Working capital grows 1% annually alongside the core operating assumptions. All forecast cash flows are discounted at year end.'),
 p('What must be challenged','SectionKW'),p('<b>Commodity exposure:</b> the sensitivities are teaching inputs, not estimated Shell exposures or management guidance. TTF is a proxy and cannot represent the global LNG contract book, refining margins, trading or hedges.<br/><b>Reinvestment:</b> capex is an assumed USD 23bn versus reported capital expenditure of USD 18.947bn. Reported cash capital expenditure of USD 20.915bn includes JV and equity investments and is a different measure. [1]<br/><b>Depletion and transition:</b> even zero perpetual growth assumes reinvestment sustains cash flow. A full model needs reserve lives, production decline, abandonment obligations and transition scenarios.'),
 p('Validation and source','SectionKW'),p('Independent calculations reproduce enterprise value and the sensitivity midpoint. Lower Brent, lower TTF and higher capex each reduce value, and restoring inputs restores the base case. The 5x5 sensitivity table varies WACC from 8-10% and terminal growth from -1% to +1%. Retrospective value at 31 December 2025 uses later-published accounts; it is not point-in-time evidence.'),
 p(f'[1] Shell, <i>Form 20-F 2025</i>, pp.42, 214, 244 and 250. <link href="{source}" color="#1756b8">Official SEC filing</link>. Reported 2025 benchmarks are Brent USD 69.1/bbl and TTF USD 11.9/MMBtu; these are historical references, not forecasts.')
])
if '--energy-only' not in __import__('sys').argv:
 build('harbour-investment-memo.pdf',[
  p('PRIVATE EQUITY / ILLUSTRATIVE BUYOUT','Deck'),p('Project Harbour\nInvestment committee case'.replace('\n','<br/>'),'TitleKW'),
  p('A fictional UK business-services acquisition. An underwriting exercise in cash generation, leverage and exit risk; no real company or completed transaction is implied.','Deck'),
  table([['Base-case gross sponsor return','Five-year result'],['MOIC',f"{RESULTS['lbo']['moic']:.2f}x"],['IRR',f"{RESULTS['lbo']['irr']:.1%}"],['Remaining debt at exit',f"GBP {RESULTS['lbo']['debt']:.1f}m"],['Sponsor equity invested','GBP 100.4m']]),
  p('Preliminary committee view','SectionKW'),p('The case generates an 18.0% gross IRR without multiple expansion. That is a model output, not proof of an investable opportunity. An illustrative 20% gross hurdle is not met; the committee would require a lower entry price, better supported operating economics or a different return requirement before proceeding. The 20% hurdle is a learning assumption, not an industry standard.'),
  p('Transaction structure','SectionKW'),p('Entry revenue is GBP 100m at a 20% EBITDA margin. A 9.0x entry multiple implies GBP 180m enterprise value. Debt of GBP 90m (4.5x EBITDA), fees of GBP 5.4m and GBP 5m minimum cash require GBP 100.4m sponsor equity. The cash-free, debt-free acquisition convention avoids mixing target debt with financing debt.'),
  p('Value-creation case','SectionKW'),p('Revenue grows at an assumed 6% a year and EBITDA margin increases linearly to 22% over five years. Free cash flow repays debt after cash interest, tax, capex and incremental working capital. Exit EBITDA reaches GBP 29.4m; applying the same 9.0x multiple generates GBP 265.0m enterprise value before exit fees and debt.'),
  p('Evidence status','SectionKW'),p('All operating and transaction inputs are synthetic. There are no observed customer cohorts, contracts, quality-of-earnings data or lender commitments. This new AI-assisted portfolio exercise is designed to demonstrate modelling discipline and investment judgement.'),
  PageBreak(),p('Underwriting & model controls','TitleKW'),
  table([['Driver','Illustrative assumption'],['Entry / exit EBITDA multiple','9.0x / 9.0x'],['Revenue growth / exit EBITDA margin','6.0% / 22.0%'],['Initial leverage / interest rate','4.5x EBITDA / 8.0% on opening debt'],['Tax / capex / D&A','25% / 3% of sales / 2% of sales'],['Incremental working capital','10% of incremental sales'],['Cash sweep / exit costs','100% of surplus cash / 2% of exit EV']]),
  p('Cash-flow and return mechanics','SectionKW'),p('Interest uses beginning-of-year debt, avoiding circularity. Taxes apply to positive EBIT less interest; tax losses are not carried forward. Debt paydown is capped at opening debt. Cash generated after debt repayment accumulates and is added to exit equity proceeds. Sponsor cash flows occur at entry and the end of year five, with no interim distributions.'),
  p('Required diligence before a real investment','SectionKW'),p('<b>Commercial:</b> customer concentration, churn, contracted recurring revenue, pricing power and organic versus acquired growth.<br/><b>Financial:</b> quality of earnings, cash conversion, maintenance versus growth capex, seasonality and normalised working capital.<br/><b>Debt:</b> lender appetite, mandatory amortisation, interest deductibility, hedging, covenant headroom and refinancing risk.<br/><b>Exit:</b> credible buyer universe, sustainable margins, exit multiple compression and transaction costs.'),
  p('Controls and limitations','SectionKW'),p('Sources and uses reconcile; debt cannot be repaid below zero; negative cash availability raises a funding-shortfall flag. Independent calculations reproduce MOIC and IRR, and a lower exit multiple reduces returns. Gross sponsor returns exclude fund fees, carried interest and investor taxes. The simplified model omits revolvers, refinancing, bolt-ons, covenants and interest-deductibility limits. Do not interpret a zero funding-shortfall flag as solvency assurance.'),
  p('Sources','SectionKW'),p('No external company dataset is used. The workbook Assumptions sheet contains every synthetic financial input. Definitions: MOIC = exit equity proceeds / initial sponsor equity; five-year IRR = MOIC^(1/5) - 1 for the assumed two-date cash flows.')
 ])
dest=ROOT/'research-downloads'/'karlo';dest.mkdir(parents=True,exist_ok=True)
for file in (['shell-energy-dcf.xlsx','shell-energy-valuation-note.pdf'] if '--energy-only' in __import__('sys').argv else ['shell-energy-dcf.xlsx','harbour-lbo.xlsx','shell-energy-valuation-note.pdf','harbour-investment-memo.pdf']):shutil.copy2(OUT/file,dest/file)
print('Updated local project downloads:',dest)
POPPLER=Path('C:/Users/karlo/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin/pdftoppm.exe')
for pdf in (['shell-energy-valuation-note'] if '--energy-only' in __import__('sys').argv else ['shell-energy-valuation-note','harbour-investment-memo']):
 subprocess.run([str(POPPLER),'-scale-to','1400','-png',str(OUT/(pdf+'.pdf')),str(OUT/pdf)],check=True,capture_output=True)
