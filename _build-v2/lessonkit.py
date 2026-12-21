import re,os,json,html
from course_port import HDR,FOOT
COURSES={
 'equity-analysis':('Equity Analysis','MSc Course · Equity'),
 'risk-management':("Financial Institutions' Risk Management",'MSc Course · Risk'),
 'quantitative-research-methods':('Quantitative Research Methods','MSc Course · Methods'),
}
def F(label,tex,note=None,eq=None):
    n=f'<div class="note">{note}</div>' if note else ''
    e=f'<span class="eqno">{eq}</span>' if eq else ''
    return f'<div class="formula"><div class="f-label">{label}{e}</div><div class="mjx-row">$$ {tex} $$</div>{n}</div>'
def EX(title,given,sol,ans,tag="Worked example"):
    return f'<div class="example"><div class="ex-head"><span class="ex-tag">{tag}</span><h4>{title}</h4></div><div class="ex-body"><p>{given}</p><details><summary>Show solution</summary><div class="sol">{sol}<span class="answer">{ans}</span></div></details></div></div>'
def CO(label,text,kind="concept"):
    return f'<div class="callout {kind}"><span class="ct-label">{label}</span><p>{text}</p></div>'
def TK(items):
    return '<div class="takeaways"><h4>Key takeaways</h4><ul>'+''.join(f'<li>{i}</li>' for i in items)+'</ul></div>'
def Q(qs):
    out='<h2 id="check">Check your understanding</h2>'
    for q,opts,right,why in qs:
        o=''.join(f'<button type="button" class="opt" data-i="{i}">{t}</button>' for i,t in enumerate(opts))
        out+=f'<div class="check-q" data-right="{right}"><div class="q">{q}</div><div class="opts">{o}</div><div class="why">{why}</div></div>'
    return out
QJS="""<script>document.querySelectorAll('.check-q').forEach(function(q){q.querySelectorAll('.opt').forEach(function(b){b.addEventListener('click',function(){if(q.classList.contains('done'))return;var r=+q.dataset.right;q.classList.add('done');q.querySelectorAll('.opt').forEach(function(x,i){if(i===r)x.classList.add('right');else if(x===b)x.classList.add('wrong')})})})});</script>"""
def lesson(course,n,slug,title,desc,summary,lead,toc,outcomes,body,takeaways,quiz,prev,nxt):
    cname,tag=COURSES[course]
    tocs=''.join(f'<a href="#{a}">{t}</a>' for a,t in toc+[('check','Check your understanding')])
    outs=''.join(f'<li>{o}</li>' for o in outcomes)
    pv=f'<a class="prev" href="{prev[0]}"><span class="dir">← Previous</span><span class="ttl">{prev[1]}</span></a>'
    nx=f'<a class="next" href="{nxt[0]}"><span class="dir">Next →</span><span class="ttl">{nxt[1]}</span></a>' if nxt else '<a class="next disabled" href="#"><span class="dir">End of course</span><span class="ttl">&nbsp;</span></a>'
    main=f'''<div class="topbar"><button class="menu-btn" id="menuBtn" aria-label="Course menu">☰</button><a class="home" href="/education.html"><span class="dot"></span> Education</a><span class="sep">/</span><a class="crumb" href="/courses/{course}.html">{cname}</a><span class="spacer"></span><div class="tb-progress" data-progress-course="{course}" title="Your progress in this course"><div class="pbar"><i></i></div><span class="pct">0%</span></div></div>
<div class="lesson-app"><aside class="curric" id="curric" aria-label="Course curriculum"></aside><div class="scrim" id="scrim"></div>
<main class="reading" id="main"><div class="reading-inner">
<div class="lesson-meta">Lesson {int(n)} · {cname}</div><h1>{title}</h1><p class="summary">{summary}</p>
<details class="contents"><summary>On this page</summary><div class="toc-grid">{tocs}</div></details>
<p class="lead">{lead}</p>
<div class="outcomes-card"><h4>Learning outcomes</h4><ol>{outs}</ol></div>
{body}
{TK(takeaways)}
{Q(quiz)}
<div class="complete-row"><button class="mark-btn" id="markBtn"><span class="ck">✓</span><span class="lbl">Mark lesson complete</span></button><span class="hint">Saved in your browser. Your progress bars update automatically.</span></div>
<nav class="lesson-nav">{pv}{nx}</nav>
</div>
<footer class="course-foot"><p class="disc">Educational material for MSc-level study. Not investment advice. Figures are illustrative teaching examples.</p><a href="/courses/{course}.html">← {cname}</a></footer></main></div>
<script src="/assets/progress.js"></script><script src="/assets/courses-data.js"></script><script src="/assets/courses-ui.js"></script>{QJS}
'''
    head=f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} · {cname} | The Market Brief Daily</title>
<meta name="description" content="{desc}">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Schibsted+Grotesk:wght@400..800&family=Newsreader:opsz,wght@6..72,400..600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/mbd.css?v=2"><link rel="stylesheet" href="/assets/course.css"><link rel="stylesheet" href="/assets/mbd-course.css?v=2">
<link rel="icon" href="/assets/favicon.svg">
<script>MathJax={{tex:{{inlineMath:[['\\\\(','\\\\)']],displayMath:[['$$','$$'],['\\\\[','\\\\]']]}},svg:{{fontCache:'global'}}}};</script>
<script src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-mml-chtml.js" async></script>
</head>
<body class="course-page" data-course="{course}" data-lesson="{n}">
'''
    open(f'/tmp/build/courses/{slug}.html','w').write(head+HDR+main+FOOT+'\n</body>\n</html>\n')

def scatter(xs,ys,line=None,xl='',yl='',w=640,h=340):
    import numpy as np
    xs=np.array(xs);ys=np.array(ys);L,R,T,B=56,16,12,44
    x0,x1=xs.min()-.5,xs.max()+.5;y0,y1=ys.min()-1,ys.max()+1
    X=lambda v:L+(v-x0)/(x1-x0)*(w-L-R);Y=lambda v:T+(y1-v)/(y1-y0)*(h-T-B)
    s=f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="Scatter plot of {yl} against {xl}" style="width:100%;height:auto;font:12px Schibsted Grotesk,sans-serif">'
    for gx in range(int(np.ceil(x0)),int(x1)+1,2): s+=f'<line x1="{X(gx)}" x2="{X(gx)}" y1="{T}" y2="{h-B}" stroke="#E7EBE9"/><text x="{X(gx)}" y="{h-B+16}" text-anchor="middle" fill="#4B5D57">{gx}</text>'
    for gy in range(int(np.ceil(y0)),int(y1)+1,2): s+=f'<line x1="{L}" x2="{w-R}" y1="{Y(gy)}" y2="{Y(gy)}" stroke="#E7EBE9"/><text x="{L-8}" y="{Y(gy)+4}" text-anchor="end" fill="#4B5D57">{gy}</text>'
    s+=f'<line x1="{L}" x2="{w-R}" y1="{Y(0)}" y2="{Y(0)}" stroke="#7A8A84"/><line x1="{X(0)}" x2="{X(0)}" y1="{T}" y2="{h-B}" stroke="#7A8A84"/>'
    for a,b in zip(xs,ys): s+=f'<circle cx="{X(a):.1f}" cy="{Y(b):.1f}" r="3.6" fill="#118A5E" fill-opacity=".7" stroke="#fff" stroke-width="1"/>'
    if line: a,b=line; s+=f'<line x1="{X(x0)}" y1="{Y(a+b*x0)}" x2="{X(x1)}" y2="{Y(a+b*x1)}" stroke="#C28A2C" stroke-width="2.5"/>'
    s+=f'<text x="{(L+w-R)/2}" y="{h-8}" text-anchor="middle" fill="#0E2A23">{xl}</text><text transform="rotate(-90)" x="{-(T+h-B)/2}" y="14" text-anchor="middle" fill="#0E2A23">{yl}</text></svg>'
    return s

def CHART(id,title,sub): return f'<div class="chart"><h3>{title}</h3><div class="csub">{sub}</div><div id="{id}"></div></div>'
def BARJS(id,labels,vals,fmt="v.toFixed(1)",colors=None,name='Value',ref=None):
    c=f",colors:{json.dumps(colors)}" if colors else ",color:'#118A5E'"
    r=f",ref:{json.dumps(ref)}" if ref else ""
    return f"<script>MBD.bar(document.getElementById('{id}'),{{labels:{json.dumps(labels)},series:[{{name:{json.dumps(name)}{c},values:{json.dumps([float(v) for v in vals])}}}],fmt:function(v){{return {fmt}}},valueLabels:true{r}}});</script>"
def LINEJS(id,x,series,fmt="v.toFixed(1)",xlabel='',xfmt="v"):
    s=','.join("{name:%s,color:%s,values:%s}"%(json.dumps(n),json.dumps(c),json.dumps([float(v) for v in vals])) for n,c,vals in series)
    return f"<script>MBD.line(document.getElementById('{id}'),{{x:{json.dumps([float(v) for v in x])},series:[{s}],fmt:function(v){{return {fmt}}},xlabel:{json.dumps(xlabel)},xfmt:function(v){{return {xfmt}}}}});</script>"
CHARTLIB='<script src="/assets/mbd-charts.js?v=2"></script>'
def fill(body,d):
    for k,v in d.items(): body=body.replace('@'+k+'@',str(v))
    return body
