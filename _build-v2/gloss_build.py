import sys,json,html,re,os
sys.path.insert(0,'/tmp');sys.path.insert(0,'/tmp/build')
from pagekit import page
from gloss_terms import N
old=json.load(open('/tmp/oldterms.json'))
alias={'five-factor-model-alias':'five-factor-model','cdo':'collateralised-debt-obligation','conditional-var-cvar-expected-shortfall':'conditional-var','dcf':'discounted-cash-flow','price-to-earnings-hyphen':'price-to-earnings','internal-rate-of-return-short':'internal-rate-of-return','liability-driven-investing-short':'liability-driven-investing','price-to-book-hyphen':'price-to-book','yield-to-maturity-alias':'yield-to-maturity','momentum-factor':'momentum','mortgage-backed-security-mbs':'mortgage-backed-security','price-to-earnings-pe':'price-to-earnings','conditional-var-expected-shortfall':'conditional-var','asset-backed-security':'asset-backed-security'}
T={}
for x in old:
    if x['id'] in alias and alias[x['id']]!=x['id']: continue
    l=x.get('lesson') or ''
    T[x['id']]=dict(id=x['id'],term=x['term'],topic=x['topic'],simple=x['simple'],academic=x.get('academic',''),formula=x.get('formula',''),tex=False,example=x.get('example',''),limits=x.get('limits',''),application=x.get('application',''),related=x.get('related',[]),lesson=('/'+l) if l and not l.startswith('/') else l,llabel='Library module',new=False)
for i,t,tp,d,f,l,rel in N:
    e=T.get(i)
    if e:  # override the lesson link and add formula
        e['lesson']=l;e['llabel']='Lesson'
        if f and not e['formula']: e['formula']=f;e['tex']=True
        continue
    T[i]=dict(id=i,term=t,topic=tp,simple=d,academic='',formula=f,tex=True,example='',limits='',application='',related=rel,lesson=l,llabel='Lesson',new=True)
for t in T.values():
    t['related']=[alias.get(r,r) for r in t['related']]
    t['related']=[r for r in dict.fromkeys(t['related']) if r in T and r!=t['id']]
# topics, order by count
import collections
tc=collections.Counter(t['topic'] for t in T.values())
topics=sorted(tc)
terms=sorted(T.values(),key=lambda t:re.sub(r'[^a-z0-9]','',t['term'].lower()))
e=html.escape
def sort_letter(t):
    c=re.sub(r'[^A-Za-z0-9]','',t['term'])[:1].upper();return c if c.isalpha() else '#'
def entry(t):
    L=sort_letter(t)
    h=f'<details class="gt" id="{t["id"]}" data-topic="{e(t["topic"])}" data-l="{L}" data-q="{e((t["term"]+" "+t["simple"]).lower())}"><summary><span class="tn">{e(t["term"])}</span><span class="tp">{e(t["topic"])}</span><span class="sd">{e(t["simple"])}</span></summary><div class="gb">'
    if t['academic']: h+=f'<p>{e(t["academic"])}</p>'
    if t['formula']:
        h+=('<div class="fm">\\['+t['formula']+'\\]</div>') if t['tex'] else f'<div class="fm pl">{e(t["formula"])}</div>'
    if t['example']: h+=f'<p><b>Example.</b> {e(t["example"])}</p>'
    if t['application']: h+=f'<p><b>Used for.</b> {e(t["application"])}</p>'
    if t['limits']: h+=f'<p><b>Limits.</b> {e(t["limits"])}</p>'
    foot=[]
    if t['related']: foot.append('<span class="rl">Related: '+' '.join(f'<a href="#{r}" data-go="{r}">{e(T[r]["term"])}</a>' for r in t['related'])+'</span>')
    if t['lesson']: foot.append(f'<a class="ls" href="{t["lesson"]}">{t["llabel"]} &rarr;</a>')
    if foot: h+='<div class="ft">'+''.join(foot)+'</div>'
    return h+'</div></details>'
body=''.join(entry(t) for t in terms)
letters=sorted({sort_letter(t) for t in terms})
S='''<style>
.gtool{display:grid;gap:12px;margin:22px 0 8px}.gtool input[type=search]{width:100%;padding:13px 14px;border:1px solid var(--ink);border-radius:0;font:inherit;font-size:16px;background:#fff;color:var(--ink)}
.gtool input:focus-visible,.gchip:focus-visible,.az button:focus-visible,.gt summary:focus-visible{outline:2px solid var(--brass);outline-offset:2px}
.chips{display:flex;flex-wrap:wrap;gap:6px}.gchip{border:1px solid var(--hair);background:#fff;padding:7px 12px;font:inherit;font-size:13px;cursor:pointer;color:var(--ink2);border-radius:0}.gchip[aria-pressed=true]{background:var(--ink);color:#fff;border-color:var(--ink)}
.az{display:flex;flex-wrap:wrap;gap:2px}.az button{border:0;background:none;font:inherit;font-size:13px;min-width:28px;padding:6px 4px;cursor:pointer;color:var(--ink2)}.az button[aria-pressed=true]{background:var(--brass);color:#fff}.az button:disabled{opacity:.3;cursor:default}
.gcount{font-size:13px;color:var(--ink2);margin:6px 0 4px}
.gt{border-bottom:1px solid var(--hair)}.gt:first-of-type{border-top:2px solid var(--ink)}.gt summary{list-style:none;cursor:pointer;display:grid;grid-template-columns:minmax(0,260px) minmax(0,1fr) auto;gap:4px 18px;padding:15px 0;align-items:baseline}.gt summary::-webkit-details-marker{display:none}
.gt .tn{font-family:Newsreader,Georgia,serif;font-size:19px;font-weight:600;color:var(--ink)}.gt .tp{grid-column:3;grid-row:1;font-size:12px;color:var(--ink2);white-space:nowrap}.gt .sd{grid-column:2;grid-row:1;color:var(--ink2);font-size:15px}
.gt[open] summary{border-bottom:1px dotted var(--hair)}.gt[open] .tn{color:#118A5E}
.gb{padding:14px 0 20px 0;max-width:74ch}.gb p{margin:0 0 10px;color:var(--ink2)}.gb b{color:var(--ink)}
.fm{margin:12px 0;padding:12px 16px;background:var(--stone,#F2F4F3);border-left:3px solid var(--brass);overflow-x:auto}.fm.pl{font-family:ui-monospace,Menlo,monospace;font-size:14px}
.ft{display:flex;flex-wrap:wrap;gap:8px 22px;margin-top:12px;font-size:14px;align-items:baseline}.ft a{color:#0E3B30;text-decoration:underline;text-decoration-color:var(--brass);text-underline-offset:3px}.rl a{margin-right:10px}.ls{font-weight:600}
.gt.hit{outline:2px solid var(--brass);outline-offset:2px}
@media(max-width:700px){.gt summary{grid-template-columns:1fr auto}.gt .sd{grid-column:1/-1;grid-row:2}.gt .tp{grid-column:2;grid-row:1}}
</style>
<script>window.MathJax={tex:{inlineMath:[['\\\\(','\\\\)']],displayMath:[['\\\\[','\\\\]'],['$$','$$']]},options:{skipHtmlTags:['script','noscript','style','textarea']}};</script>
<script defer src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-chtml.js"></script>'''
chips='<button class="gchip" aria-pressed="true" data-t="">All ('+str(len(terms))+')</button>'+''.join(f'<button class="gchip" aria-pressed="false" data-t="{e(t)}">{e(t)} ({tc[t]})</button>' for t in topics)
az='<div class="az" role="group" aria-label="Filter by letter">'+''.join(f'<button data-l="{l}" aria-pressed="false">{l}</button>' for l in letters)+'</div>'
blocks=S+f'''<div class="blk" id="terms"><h2>Terms</h2><p class="lead">Plain-English definitions first; open any entry for the formula, an example and the lesson that covers it. {len(terms)} terms across {len(topics)} topics.</p>
<div class="gtool"><input type="search" id="gq" placeholder="Search terms, for example duration, p-value, LCR" aria-label="Search the glossary"><div class="chips" id="gt" role="group" aria-label="Filter by topic">{chips}</div>{az}</div>
<p class="gcount" id="gc" aria-live="polite"></p><div id="gl">{body}</div><p id="gn" hidden>No term matches. Try a shorter search or clear the filters.</p></div>'''
js='''(function(){var q=document.getElementById('gq'),items=[].slice.call(document.querySelectorAll('.gt')),tb=[].slice.call(document.querySelectorAll('.gchip')),lb=[].slice.call(document.querySelectorAll('.az button')),T='',L='';
function run(){var s=q.value.trim().toLowerCase(),n=0;items.forEach(function(i){var ok=(!T||i.dataset.topic===T)&&(!L||i.dataset.l===L)&&(!s||i.dataset.q.indexOf(s)>-1);i.hidden=!ok;if(ok)n++});
document.getElementById('gc').textContent=n+' of '+items.length+' terms';document.getElementById('gn').hidden=n>0}
q.addEventListener('input',run);tb.forEach(function(b){b.addEventListener('click',function(){T=b.dataset.t;tb.forEach(function(x){x.setAttribute('aria-pressed',x===b)});run()})});
lb.forEach(function(b){b.addEventListener('click',function(){var on=b.getAttribute('aria-pressed')==='true';L=on?'':b.dataset.l;lb.forEach(function(x){x.setAttribute('aria-pressed',x===b&&!on)});run()})});
function go(id){var t=document.getElementById(id);if(!t)return;q.value='';T='';L='';tb.forEach(function(x,i){x.setAttribute('aria-pressed',i===0)});lb.forEach(function(x){x.setAttribute('aria-pressed',false)});run();t.open=true;t.classList.add('hit');t.scrollIntoView({block:'center'});setTimeout(function(){t.classList.remove('hit')},1800);if(window.MathJax&&MathJax.typesetPromise)MathJax.typesetPromise([t])}
document.addEventListener('click',function(e){var a=e.target.closest('[data-go]');if(a){e.preventDefault();history.replaceState(null,'','#'+a.dataset.go);go(a.dataset.go)}});
document.addEventListener('toggle',function(e){if(e.target.open&&window.MathJax&&MathJax.typesetPromise)MathJax.typesetPromise([e.target])},true);
if(location.hash)go(location.hash.slice(1));else run()})();'''
page("glossary.html","Finance glossary","A finance glossary with plain-English definitions, formulas and worked examples, linked to the lesson notes that cover each term.",
 '<a href="/">Home</a> / <a href="/education.html">Education</a> / Glossary',"Finance glossary",f"{len(terms)} terms in plain English, with the formula, an example and the lesson that covers each one.",
 "library-research.jpg","A research library",[("terms","Terms")],blocks,"Missing a term?","Tell me which term or definition to add or correct.","Glossary%20term",js=js,nav="Education")
print(len(terms),len(topics))
