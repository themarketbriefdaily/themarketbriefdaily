import json
HOME=open("/tmp/build/index.html").read()
def page(path,title,desc,crumb,h1,lead,img,alt,toc,blocks,cta_h,cta_p,cta_subj,js="",nav="Research"):
    head=HOME[:HOME.index("<body>")]
    head=head.replace("<title>The Market Brief Daily | Independent market research, London</title>",f"<title>{title} | The Market Brief Daily</title>")
    head=head.replace('content="Independent macro, strategy and company research from London. Every result states how it was tested."',f'content="{desc}"')
    hdr=HOME[HOME.index('<a class="vh"'):HOME.index("<main")].replace(f'<a href="/{"research" if nav=="Research" else "strategies"}.html">{nav}</a>',f'<a href="/{"research" if nav=="Research" else "strategies"}.html" aria-current="page">{nav}</a>')
    foot=HOME[HOME.index("<footer>"):HOME.index("<script>")]
    tocs="".join(f'<a href="#{i}">{l}</a>' for i,l in toc)
    body=f'''<body>
{hdr}<main id="main">
<div class="phead"><img src="/assets/images/{img}" alt="{alt}">
 <div class="wrap"><div class="crumb">{crumb}</div><h1>{h1}</h1><p>{lead}</p></div></div>
<div class="sec"><div class="wrap page">
<nav class="toc" aria-label="On this page">{tocs}</nav>
<div>
{blocks}
</div></div></div>
<div class="split" id="institutional">
 <div class="ph"><img src="/assets/images/glass-tower.jpg" alt="Office floors lit at night in a glass tower" loading="lazy"></div>
 <div class="tx"><h2>{cta_h}</h2><p>{cta_p}</p><a class="btn" href="mailto:karlo.weeks@gmail.com?subject={cta_subj}" style="margin-top:28px">Request access</a></div>
</div>
</main>
{foot}<script src="/assets/mbd-charts.js?v=3"></script>
<script>
{js}
const links=[...document.querySelectorAll('.toc a')],secs=links.map(a=>document.querySelector(a.getAttribute('href')));
const io=new IntersectionObserver(es=>{{es.forEach(e=>{{if(e.isIntersecting)links.forEach(a=>a.classList.toggle('on',a.getAttribute('href')==='#'+e.target.id))}})}},{{rootMargin:'-30% 0px -60% 0px'}});secs.forEach(s=>s&&io.observe(s));
</script>
</body>
</html>
'''
    open("/tmp/build/"+path,"w").write(head+body)
def heat(rows,cols,grid,caption,fmtc,fmtr,fmtv,center,chosen=None,lo=None,hi=None):
    allv=[v for r in grid for v in r];lo=min(allv) if lo is None else lo;hi=max(allv) if hi is None else hi
    h=f'<div class="scroll"><table class="heat"><caption>{caption}</caption><thead><tr><th scope="col"></th>'+"".join(f'<th scope="col">{fmtc(c)}</th>' for c in cols)+"</tr></thead><tbody>"
    for i,r in enumerate(rows):
        h+=f'<tr><th scope="row">{fmtr(r)}</th>'
        for j,v in enumerate(grid[i]):
            if center is None:
                t=(v-lo)/(hi-lo+1e-9);L=94-t*58;bg=f"hsl(158 52% {L:.0f}%)";fg="#fff" if L<60 else "#0E2A23"
            else:
                d=v-center;span=max(hi-center,center-lo);t=min(1,abs(d)/span);L=95-t*50
                bg=(f"hsl(158 52% {L:.0f}%)" if d>=0 else f"hsl(38 62% {L:.0f}%)") if abs(d)>1e-9 else "#EEF0EF";fg="#fff" if L<62 else "#0E2A23"
            m=' class="ch"' if chosen==(i,j) else ""
            h+=f'<td{m} style="background:{bg};color:{fg}">{fmtv(v)}</td>'
        h+="</tr>"
    return h+"</tbody></table></div>"
