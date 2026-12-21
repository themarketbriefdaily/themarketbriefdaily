from lessonkit import *
b=.5;roe=.12;g=b*roe;r=.09
pe_f=(1-b)/(r-g);pb=(roe-g)/(r-g);pe_t=pe_f*(1+g)
peers=[12,15,18,40]; am=sum(peers)/4; med=sorted(peers)[1:3]; med=sum(med)/2; hm=4/sum(1/x for x in peers)
eps=2.50
ebitda=250;mult=8.0;nd=600;sh=100;eq=mult*ebitda-nd;ps=eq/sh
body=r'''
<h2 id="why">What a multiple is</h2>
<p>A <strong>multiple</strong> is price (or enterprise value) divided by a measure of what the business earns or owns. It is a shortcut: instead of forecasting every cash flow, you compare the price paid per unit of earnings, book value, sales or EBITDA with the same ratio for similar firms. Multiples are the common language of markets, and also the easiest tool to misuse.</p>
<p>The key idea of this lesson is that a multiple is not an alternative to fundamental valuation. It is a <em>compressed form of it</em>. Every multiple can be written in terms of growth, returns on capital and the cost of capital. Once you can do that, you know what a "cheap" multiple means.</p>
<h2 id="justified">Deriving multiples from fundamentals</h2>
<p>Start with the Gordon growth model for a firm with dividend payout ratio \(1-b\) and constant growth \(g\):</p>
''' + F('Justified (forward) P/E',r'\frac{P_0}{eps_1}=\frac{1-b}{r-g}','Higher payout raises P/E, higher growth raises it, a higher required return lowers it. Growth itself comes from reinvestment: \(g=b\times ROE\).') + F('Justified price-to-book',r'\frac{P_0}{B_0}=\frac{ROE-g}{r-g}','Equal to 1 when ROE equals the cost of equity. A firm earns a premium to book only if its ROE exceeds \(r\), and the premium is larger the more growth it can sustain.') + EX('Justified multiples',
'A firm has a retention ratio of 50%, a return on equity of 12% and a cost of equity of 9%. Find the sustainable growth rate and the justified forward P/E and P/B.',
r'''<p>\(g=b\times ROE=0.5\times12\%=6\%\). Forward P/E \(=0.5/(0.09-0.06)=\) <strong>@PEF@</strong>. P/B \(=(0.12-0.06)/(0.09-0.06)=\) <strong>@PB@</strong>.</p>
<p>The two are consistent: P/E times ROE is \(@PEF@\times0.12=@PB@\). A firm trading at 20 times earnings with these fundamentals is priced for more growth, a lower required return or higher returns than assumed.''','Justified P/E @PEF@, P/B @PB@')+r'''
<h2 id="comps">The comparable-firm method</h2>
<p>The practical method has four steps: choose a peer group that shares growth, risk and returns on capital; compute the chosen multiple for each; summarise the peer multiples; apply the summary to the target's own earnings, book or EBITDA. The choices that matter are about <em>which firms</em> and <em>which summary</em>.</p>
<ul>
<li><strong>Peer selection.</strong> Same industry is a start, not an end. Two firms in one industry with different growth, margins or leverage should not trade on the same multiple.</li>
<li><strong>Averaging.</strong> Multiples are skewed, since a very low denominator creates a very high ratio. The arithmetic mean is pulled up by outliers, and the <strong>harmonic mean</strong> (the average of the inverse, \(1/\text{mean}(E/P)\)) is more appropriate because it treats the earnings yield symmetrically. The median is the robust alternative.</li>
<li><strong>Trailing or forward.</strong> Forward multiples reflect expected performance and are less affected by one-off items, but they inherit forecast optimism. Use the same basis for the target and the peers.</li>
</ul>
''' + EX('Value a firm from peer P/E ratios','Four peers trade on P/E multiples of 12, 15, 18 and 40. The target\'s forward earnings per share are 2.50. Compare the arithmetic mean, the median and the harmonic mean.',
r'''<p>Arithmetic mean: <strong>@AM@x</strong>. Median: <strong>@MED@x</strong>. Harmonic mean: <strong>@HM@x</strong>.</p>
<p>Applied to earnings of 2.50, the implied prices are @PAM@, @PMED@ and @PHM@. The 40x outlier alone adds @OUT@ to the arithmetic estimate. Check whether that peer deserves its multiple (very high growth? depressed earnings?) before including it.''','Implied price range @PHM@ to @PAM@ depending on the average')+r'''
<div class="chart"><h3>Peer P/E ratios and three ways to average them</h3><div class="csub">Peers in green, the outlier in brass, averages in dark green.</div><div id="ch-pe"></div></div>
<h2 id="enterprise">Enterprise multiples</h2>
<p>Price multiples are affected by leverage: two otherwise identical firms with different debt will have different P/E ratios. <strong>Enterprise value multiples</strong> remove this by pricing the whole operating business, using enterprise value (EV) against a pre-interest measure such as EBITDA or EBIT:</p>
''' + F('Enterprise value bridge',r'EV=\text{Market cap}+\text{Net debt}+\text{Minorities}+\text{Pension deficit}+\text{Lease debt}-\text{Associates}','To value equity from an EV multiple, work back: equity value = EV minus the same claims.') + EX('EV/EBITDA to a share price','Peers trade at an average of 8.0x EV/EBITDA. The target has EBITDA of 250, net debt of 600 and 100 shares in issue.',
'<p>\\(EV=8.0\\times250=2{,}000\\). Equity \\(=2{,}000-600=1{,}400\\). Per share: <strong>@PS@</strong>.</p><p>Note the leverage. A 10% error in the multiple (0.8x) moves EV by 200, which is a @LEV@% change in equity value, because net debt is fixed.','Implied equity value of 1,400, or @PS@ a share')+r'''
<h2 id="choose">Choosing the right multiple</h2>
<div class="scroll"><table><thead><tr><th>Multiple</th><th>Works best when</th><th>Watch for</th></tr></thead><tbody>
<tr><td>P/E</td><td>Stable, profitable firms with similar leverage</td><td>Distorted by one-offs, leverage and accounting choices</td></tr>
<tr><td>P/B</td><td>Banks, insurers and asset-heavy firms</td><td>Meaningless for asset-light firms with unrecorded intangibles</td></tr>
<tr><td>EV/EBITDA</td><td>Capital-intensive firms, cross-capital-structure comparison</td><td>Ignores capex and depreciation, so can flatter heavy investors</td></tr>
<tr><td>EV/Sales</td><td>Early-stage or loss-making firms</td><td>Ignores margins entirely</td></tr>
<tr><td>P/E on average earnings (CAPE)</td><td>Cyclical firms and whole markets</td><td>Long, backward-looking window; slow to adapt to structural change</td></tr>
</tbody></table></div>
<p>For cyclical firms, current earnings sit at a peak or trough and make the P/E misleading. Using <strong>normalised or cycle-averaged earnings</strong>, as in Shiller's cyclically adjusted P/E, smooths the cycle.</p>
''' + CO('Rule','Never use a multiple without asking what growth, returns and risk it implies. A cheap multiple on a business with falling returns is not cheap. If a stock\'s multiple is far from the justified multiple, either the price or your forecast is wrong, and the exercise is to find out which.','warn')
for k,v in {'PEF':f'{pe_f:.1f}x','PB':f'{pb:.1f}x','AM':f'{am:.1f}','MED':f'{med:.1f}','HM':f'{hm:.1f}','PAM':f'{am*eps:.1f}','PMED':f'{med*eps:.1f}','PHM':f'{hm*eps:.1f}','OUT':f'{(am-sum(peers[:3])/3)*eps:.1f}','PS':f'{ps:.1f}','LEV':f'{(0.8*ebitda/eq)*100:.0f}'}.items(): body=body.replace('@'+k+'@',v)
body+='''<script src="/assets/mbd-charts.js?v=2"></script><script>MBD.bar(document.getElementById('ch-pe'),{labels:['Peer A','Peer B','Peer C','Peer D','Arithmetic','Median','Harmonic'],series:[{name:'P/E',values:[12,15,18,40,%.1f,%.1f,%.1f],colors:['#118A5E','#118A5E','#118A5E','#C28A2C','#0E3B30','#0E3B30','#0E3B30']}],fmt:function(v){return v.toFixed(1)+'x'},valueLabels:true});</script>'''%(am,med,hm)
lesson('equity-analysis','09','equity-analysis-09-multiples','Fundamental Valuation and Market Multiples',
 'Deriving justified P/E and P/B from fundamentals, the comparable-firm method, averaging multiples, enterprise value multiples and choosing the right multiple.',
 'Multiples are compressed valuation models. This lesson derives them from growth, return and the cost of capital, then covers the comparable-firm method, the harmonic mean, and enterprise multiples.',
 'A multiple is only cheap or expensive relative to the growth, returns and risk it implies.',
 [('why','What a multiple is'),('justified','Deriving multiples from fundamentals'),('comps','The comparable-firm method'),('enterprise','Enterprise multiples'),('choose','Choosing the right multiple')],
 ['Derive justified P/E and P/B ratios from the Gordon growth model.','Apply the comparable-firm method and choose an appropriate average of peer multiples.','Move between enterprise value and equity value using an EV bridge.','Select the multiple that suits a given firm and explain its limits.'],
 body,
 ['Multiples are <strong>compressed fundamental models</strong>. P/E depends on payout, growth and required return; P/B on ROE relative to the cost of equity.','Use <strong>comparable firms</strong> carefully. Peer selection and the average (harmonic or median, not an outlier-driven mean) change the answer.','<strong>EV multiples</strong> neutralise leverage. Bridge back to equity with all debt-like claims.','Match the multiple to the business, and normalise for cycles.'],
 [('A firm has ROE of 12%, retention of 50% and cost of equity of 9%. Its justified forward P/E is…',['10.0x','12.5x','16.7x','20.0x'],2,'\\(g=6\\%\\); \\(P/E=0.5/(0.09-0.06)=16.7\\).'),
  ('Why prefer the harmonic mean to the arithmetic mean for P/E?',['It is always lower','It averages the earnings yield, which limits the pull of very high multiples','It ignores the denominator','It is required by accounting standards'],1,'Averaging the inverse (earnings yield) treats low and high multiples symmetrically.'),
  ('Which firms is P/B most suitable for?',['Asset-light software firms','Banks and insurers with balance sheets close to market value','Loss-making start-ups','Firms with no debt'],1,'Financials hold assets near fair value, so book value is a meaningful anchor.')],
 ('/courses/equity-analysis-08-discount-rate.html','The Discount Rate and Implied Cost of Equity Capital'),('/courses/equity-analysis-10-revision.html','Revision'))
print(pe_f,pb,am,med,hm,ps)
