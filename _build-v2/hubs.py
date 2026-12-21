import json,subprocess,re,html
from course_port import HDR,FOOT
from sync_data import lessons_info
cur=json.loads(subprocess.check_output(['node','-e',"global=globalThis;window=global;require('/tmp/site/assets/courses-data.js');console.log(JSON.stringify(CURRICULUM))"]))
INTRO={
'equity-analysis':('MSc Course · Equity','Valuing companies from first principles. Starting from the no-arbitrage foundation of value, the course builds the dividend discount, discounted-cash-flow, residual-income and abnormal-earnings models, shows they reconcile, then covers forecasting, the Ohlson model, the discount rate and implied cost of equity, and market multiples.'),
'risk-management':('MSc Course · Risk',"How banks and other financial institutions identify, measure and manage risk: credit, interest-rate, market, liquidity and off-balance-sheet risk, capital adequacy and regulation, and the integration of risk across the firm."),
'quantitative-research-methods':('MSc Course · Methods','The statistics behind credible empirical finance: inference and hypothesis testing, OLS regression and its diagnostics, binary-choice models, model accuracy and how data is collected.'),
}
info=lessons_info()
def hub(c):
    eyebrow,intro=INTRO[c]; D=cur[c]; n=len(D['lessons'])
    items=''
    for L in D['lessons']:
        if L['built']:
            s=info[(c,L['n'])]['summary']
            items+=f'''<a class="lesson-item" data-lesson="{L['n']}" href="{L['url']}"><span class="check">✓</span><div class="li-body"><div class="li-num">Lesson {L['n']}</div><h3>{L['title']}</h3><p>{s}</p></div><span class="li-go">→</span></a>\n'''
        else:
            items+=f'''<span class="lesson-item soon"><span class="check">✓</span><div class="li-body"><div class="li-num">Lesson {L['n']}</div><h3>{L['title']}</h3><p>In preparation.</p></div><span class="tag-soon">Soon</span></span>\n'''
    t=D['title']
    page=f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{t} | The Market Brief Daily</title><meta name="description" content="{intro}">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Schibsted+Grotesk:wght@400..800&family=Newsreader:opsz,wght@6..72,400..600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/mbd.css?v=2"><link rel="stylesheet" href="/assets/course.css"><link rel="stylesheet" href="/assets/mbd-course.css?v=2"><link rel="icon" href="/assets/favicon.svg"></head>
<body class="course-page">
{HDR}<div class="topbar"><a class="home" href="/education.html"><span class="dot"></span> Education</a><span class="sep">/</span><span class="crumb">{t}</span><span class="spacer"></span><div class="tb-progress" data-progress-course="{c}"><div class="pbar"><i></i></div><span class="pct">0%</span></div></div>
<main class="idx-wrap" id="main"><div class="idx-head"><div class="eyebrow">{eyebrow}</div><h1>{t}</h1><p>{intro}</p>
<div class="idx-progress" data-progress-course="{c}"><div class="meta"><div class="t">Your progress · <span class="pfrac">0 / {n}</span> lessons</div><div class="pbar"><i></i></div><div class="s">Progress saves automatically in your browser as you complete lessons.</div></div><div class="big"><span class="pct">0%</span></div></div></div>
<div class="idx-section-title">Lessons</div><div class="lesson-list">
{items}</div></main>
<footer class="course-foot"><p class="disc">Educational material for MSc-level study. Not investment advice.</p><a href="/education.html">← All courses</a></footer>
<script src="/assets/progress.js"></script><script>(function(){{var C='{c}';function paint(){{document.querySelectorAll('.lesson-item[data-lesson]').forEach(function(el){{el.classList.toggle('done',Progress.isDone(C,el.getAttribute('data-lesson')))}})}}window.addEventListener('tmbd-progress',paint);paint()}})();</script>
{FOOT}</body></html>'''
    open(f'/tmp/build/courses/{c}.html','w').write(page)
for c in INTRO: hub(c)
print('hubs ok')
