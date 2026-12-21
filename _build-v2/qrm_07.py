from lessonkit import *
import numpy as np
rng=np.random.default_rng(3)
Nf=5000;T=10
r=rng.normal(.06,.15,(Nf,T));alive=np.ones(Nf,bool);ret=[];
cum=np.cumprod(1+r,axis=1)
died=np.zeros(Nf,bool)
# fund closes at first year its cumulative value falls below 0.75
mask=(cum<0.75)
first=np.where(mask.any(1),mask.argmax(1),T)
died=first<T
allavg=(cum[:,-1]**(1/T)-1)  # annualised if survived full period
# for dead funds annualise to death
ann=np.array([cum[i,min(first[i],T-1)]**(1/(min(first[i],T-1)+1))-1 for i in range(Nf)])
surv=ann[~died].mean();allm=ann.mean();dead_share=died.mean()
# winsor
x=np.array([2.1,1.8,2.5,1.9,2.2,2.0,2.4,1.7,2.3,38.0])
mean_raw=x.mean();med=np.median(x);lo,hi=np.percentile(x,[10,90]);xw=np.clip(x,lo,hi);mean_w=xw.mean()
body=r'''
<h2 id="why">The data decide the answer</h2>
<p>Most failures in empirical finance are not failures of statistics. They are failures of data: the sample did not contain what it should have, was cleaned in a way that changed the answer, or contained information that no one could have had at the time. This lesson is about keeping the data honest, before any model sees it.</p>
<h2 id="sources">Sources of data</h2>
<ul>
<li><strong>Primary data</strong> is collected for the question at hand: surveys, experiments, own records, a trading log. You control the design, and bear the cost.</li>
<li><strong>Secondary data</strong> is collected by others: exchanges, central banks, statistical agencies, regulators (company filings), and commercial vendors. It is cheap and broad, but you inherit their definitions, errors and revisions.</li>
<li><strong>Alternative data</strong> (web traffic, shipping, satellite, card spending) can add information, but is usually short, noisy and costly to clean, and its value fades when many users trade on it.</li>
</ul>
<p>For any source, record what it measures, how often, since when, who provides it, how it is revised, and under what licence. A series with no documentation is not usable evidence.</p>
<h2 id="sampling">Sampling and its biases</h2>
<p>A <strong>random sample</strong> gives every unit the same chance of selection and supports the inference of Lesson 2. <strong>Stratified</strong> sampling guarantees representation of subgroups. A <strong>convenience</strong> sample, whatever is easy to get, supports no such inference. Financial datasets almost always have some selection built in. The standard biases are:</p>
<ul>
<li><strong>Survivorship bias.</strong> The dataset contains only firms or funds that still exist. Failures, which had worse returns, have disappeared.</li>
<li><strong>Look-ahead bias.</strong> The analysis uses information that was not available at the decision date: accounting figures before they were published, restated rather than originally reported numbers, or an index membership known only in hindsight. The remedy is <strong>point-in-time</strong> data.</li>
<li><strong>Backfill bias.</strong> A vendor adds a fund's history when it joins the database, usually after good performance.</li>
<li><strong>Selection and self-reporting.</strong> Voluntarily reported data, such as hedge-fund returns, over-represent success.</li>
<li><strong>Data-mining bias.</strong> Choosing the sample window, universe or definition after seeing results.</li>
</ul>
''' + EX('Survivorship bias in a fund database','Simulated: 5,000 funds, each with no skill (true annual return 6%, volatility 15%). Funds close the first year their value falls to 75% of the starting level. Compare the average annualised return of funds that survive with the average of all funds.',
r'''<p>@DEAD@% of the funds close within ten years. The average annualised return of the <strong>survivors is @SURV@%</strong>, while the average over <strong>all funds is @ALL@%</strong>. Every fund follows the same process, so the all-funds figure is the honest one: the survivor-only figure flatters the group by @GAP@ percentage points a year with no skill in the data at all.''','Survivor-only average @SURV@% against @ALL@% for all funds')+r'''
<div class="chart"><h3>Average annual return, simulated no-skill funds</h3><div class="csub">Survivors only against all funds. Every fund follows the same no-skill process.</div><div id="ch-sv"></div></div>
<h2 id="clean">Cleaning without distorting</h2>
<p>Raw data contain errors: missing values, duplicate rows, unit changes, stock splits, delisted tickers reused, and extreme values. Cleaning is necessary and also a source of researcher discretion, so every step must be rule-based and recorded.</p>
<ul>
<li><strong>Missing data.</strong> Deleting incomplete rows is fine if the missingness is unrelated to the outcome. If not (firms stop reporting when they are distressed), it biases results. Impute only with a stated method.</li>
<li><strong>Corporate actions.</strong> Adjust prices for splits and dividends before computing returns, or returns will show spurious jumps.</li>
<li><strong>Alignment.</strong> Match frequencies, time zones, trading calendars and the exact dates information became public. Lag fundamentals by their publication delay.</li>
<li><strong>Outliers.</strong> Distinguish errors (a price of 0.01 for a 100 stock) from genuine extremes. Do not delete genuine extremes: they are the data that matter most for risk.</li>
</ul>
''' + EX('Winsorising an outlier','Ten price-to-earnings ratios: 2.1, 1.8, 2.5, 1.9, 2.2, 2.0, 2.4, 1.7, 2.3 and 38.0 (a data error: the true value was 2.8). Compare the raw mean, the median, and the mean after winsorising at the 10th and 90th percentiles.',
r'''<p>Raw mean: <strong>@MR@</strong>. Median: <strong>@MED@</strong>. After replacing values beyond the 10th and 90th percentiles with those percentiles, the mean is <strong>@MW@</strong>. A single entry error moved the mean from about 2.2 to @MR@. Winsorising limits the damage, but the better fix is to find and correct the error.''','Winsorising or using the median removes most of the effect of the outlier')+r'''
<h2 id="repro">Reproducibility</h2>
<p>A result no one can reproduce is a claim, not a finding. The minimum standard is: keep the raw data untouched; write every transformation as code, not as manual edits; fix random seeds; record data versions and download dates; and keep a log of every specification tried. This costs little at the start and is very hard to reconstruct later. It also protects you from your own memory, which will otherwise round "I tried a lot of things" into "I tried this".</p>
<h2 id="ethics">Legal and ethical use</h2>
<p>Data are subject to licences (many vendors forbid redistribution), to privacy law where they relate to individuals (in the UK and EU, GDPR), and to rules on material non-public information. Scraped data may breach a site's terms. When data are used for published research or for any client-facing claim, check the licence first, and cite the source.</p>
<h2 id="checklist">A data-quality checklist</h2>
<div class="scroll"><table><thead><tr><th>Question</th><th>Why it matters</th></tr></thead><tbody>
<tr><td>Does the sample include dead and delisted entities?</td><td>Survivorship bias</td></tr>
<tr><td>Was each value knowable on the date it is used?</td><td>Look-ahead bias</td></tr>
<tr><td>Are prices adjusted for splits and dividends?</td><td>Spurious returns</td></tr>
<tr><td>Were the universe and window chosen before seeing results?</td><td>Data-mining bias</td></tr>
<tr><td>Is every cleaning step rule-based and logged?</td><td>Discretion and replication</td></tr>
<tr><td>Can someone else rebuild the dataset from the raw files?</td><td>Reproducibility</td></tr></tbody></table></div>
'''
for k,val in {'DEAD':f'{dead_share*100:.0f}','SURV':f'{surv*100:.1f}','ALL':f'{allm*100:.1f}','GAP':f'{(surv-allm)*100:.1f}','MR':f'{mean_raw:.1f}','MED':f'{med:.2f}','MW':f'{mean_w:.2f}'}.items(): body=body.replace('@'+k+'@',val)
body+='''<script src="/assets/mbd-charts.js?v=2"></script><script>MBD.bar(document.getElementById('ch-sv'),{labels:['Survivors only','All funds'],series:[{name:'Average annual return',colors:['#C28A2C','#118A5E'],values:[%.2f,%.2f]}],fmt:function(v){return v.toFixed(1)+'%%'},valueLabels:true});</script>'''%(surv*100,allm*100)
lesson('quantitative-research-methods','07','qrm-07-data-collection','Data Collection',
 'Sources of data, sampling, survivorship and look-ahead bias, cleaning, winsorising, reproducibility, and legal and ethical use.',
 'Where data come from, how samples go wrong, how to clean without distorting, and the habits that make a result reproducible.',
 'Every model is only as honest as the data it is given.',
 [('why','The data decide'),('sources','Sources of data'),('sampling','Sampling and its biases'),('clean','Cleaning'),('repro','Reproducibility'),('ethics','Legal and ethical use'),('checklist','Checklist')],
 ['Classify data sources and document them properly.','Identify survivorship, look-ahead, backfill and selection biases.','Clean data with rule-based, logged procedures, including winsorising.','Describe the practices that make research reproducible.','Recognise the legal limits on using data.'],
 body,
 ['Sampling bias, not statistics, is the usual <strong>source of false findings</strong>.','<strong>Survivorship</strong> and <strong>look-ahead</strong> bias flatter results. Use point-in-time data and include dead entities.','Clean with <strong>rules, not judgement</strong>, and log every step. Do not delete genuine extremes.','<strong>Reproducibility</strong> means raw data, code, seeds and a log of everything tried.','Check <strong>licences and privacy law</strong> before using data.'],
 [('A fund database contains only funds still operating today. Reported average returns will be…',['Understated','Overstated','Unbiased','Unaffected'],1,'Failed funds, which did worse, are missing, so averages are overstated.'),
  ('Using a company\'s annual figures on its year-end date, before the report was published, is…',['Standard practice','Look-ahead bias','Survivorship bias','Winsorising'],1,'The numbers were not available to investors at that date.'),
  ('A single data-entry error creates an extreme value. The first response is to…',['Delete the whole row without comment','Find out whether it is an error, then correct or document it','Ignore it','Use it as the benchmark'],1,'Distinguish errors from genuine extremes, and record what you did.')],
 ('/courses/qrm-06-model-accuracy.html','Testing and Model Accuracy'),None)
print(dead_share,surv,allm)
