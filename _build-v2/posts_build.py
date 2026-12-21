import re,html,sys
sys.path.insert(0,"/tmp")
HOME=open("/tmp/build/index.html").read()
HEAD=HOME[:HOME.index("<body>")].replace("mbd.css?v=1","mbd.css?v=2")
HDR=HOME[HOME.index('<a class="vh"'):HOME.index("<main")]
FOOT=HOME[HOME.index("<footer>"):HOME.index("<script>")]
def shell(title,desc,body,cur=None):
    h=re.sub(r"<title>.*?</title>",f"<title>{html.escape(title)} | The Market Brief Daily</title>",HEAD)
    h=re.sub(r'(<meta name="description" content=")[^"]*',r'\g<1>'+html.escape(desc,quote=True),h)
    hd=HDR
    if cur: hd=hd.replace(f'<a href="/{cur}.html">',f'<a href="/{cur}.html" aria-current="page">')
    return h+"<body>\n"+hd+'<main id="main">'+body+"</main>\n"+FOOT+"</body></html>\n"
P=[("2026-05-28-structural-inflation-unanchored-central-banker","glass-interior.jpg","Central bankers and the inflation outlook"),
 ("2026-02-11-japan-pm-us-stocks","trading-screens.jpg","Japanese government bonds and US markets"),
 ("2026-02-09-druckenmiller-shadow","ny-skyline.jpg","US economic policy"),
 ("2026-02-07-silver-market-outlook-comex-inventory","silver-comex.jpg","Silver bars")]
posts=[]
for slug,img,alt in P:
    s=open(f"/tmp/postsrc/{slug}.html").read()
    title=html.unescape(re.search(r'<h1[^>]*>(.*?)</h1>',s,re.S).group(1).strip())
    desc=html.unescape(re.search(r'name="description" content="([^"]*)',s).group(1))
    date=re.search(r'<time datetime="([\d-]+)">([^<]+)',s)
    if not date:
        import datetime
        d=datetime.date.fromisoformat(slug[:10])
        class M:
            def group(self,i): return d.isoformat() if i==1 else d.strftime("%b %d, %Y")
        date=M()
    st=s.index("</figure>")+9; en=s.rindex('<hr',0,s.index('Enjoyed this'))
    inner=s[st:en]
    inner=re.sub(r'<h1.*?</h1>','',inner,flags=re.S);inner=re.sub(r'<p class="card-sub".*?</p>','',inner,flags=re.S)
    inner=re.sub(r'<figure.*?</figure>','',inner,flags=re.S);inner=re.sub(r'<!--.*?-->','',inner,flags=re.S)
    inner=re.sub(r'\s(class|style)="[^"]*"','',inner)
    inner=re.sub(r'<h1','<h2',inner)
    posts.append(dict(slug=slug,img=img,alt=alt,title=title,desc=desc,date=date.group(1),dl=date.group(2),body=inner.strip()))
for i,p in enumerate(posts):
    prev=posts[i+1] if i+1<len(posts) else None; nxt=posts[i-1] if i>0 else None
    nav='<div class="pnav">'+(f'<a href="/posts/{prev["slug"]}.html">&larr; {html.escape(prev["title"])}</a>' if prev else "<span></span>")+(f'<a href="/posts/{nxt["slug"]}.html">{html.escape(nxt["title"])} &rarr;</a>' if nxt else "<span></span>")+"</div>"
    body=f'''<div class="phead"><img src="/assets/images/{p["img"]}" alt="{p["alt"]}"><div class="wrap"><div class="crumb"><a href="/">Home</a> / <a href="/posts.html">The brief</a></div><h1>{html.escape(p["title"])}</h1><p>{html.escape(p["desc"])}</p></div></div>
<div class="wrap"><article class="pr"><div class="pmeta">Karlo Weeks &middot; <time datetime="{p["date"]}">{p["dl"]}</time></div>{p["body"]}
<hr><p style="font-family:var(--sans);font-size:15px;color:var(--ink3)">For information and education only. Not investment advice.</p></article>{nav}</div>
<section class="sub"><div class="wrap"><h2>Get the next brief by email</h2><p>One email when something new is published.</p><form action="https://marketbriefdaily.substack.com/subscribe" method="get" target="_blank"><input type="email" name="email" placeholder="Email address" aria-label="Email address" required><button type="submit">Subscribe</button></form><small>Delivered by Substack. Unsubscribe at any time.</small></div></section>'''
    open(f"/tmp/build/posts/{p['slug']}.html","w").write(shell(p["title"],p["desc"],body,"posts"))
cards="".join(f'<a href="/posts/{p["slug"]}.html"><div class="ph"><img src="/assets/images/{p["img"]}" alt="{p["alt"]}" loading="lazy"></div><time datetime="{p["date"]}">{p["dl"]}</time><h3>{html.escape(p["title"])}</h3><p>{html.escape(p["desc"])}</p></a>' for p in posts)
idx=f'''<div class="phead"><img src="/assets/images/hero-london-night.jpg" alt="London skyline at night"><div class="wrap"><div class="crumb"><a href="/">Home</a> / The brief</div><h1>The brief</h1><p>Shorter notes on markets and macro: the mechanism first, then what to watch.</p></div></div>
<section class="sec"><div class="wrap"><div class="bgrid">{cards}</div></div></section>
<section class="sub"><div class="wrap"><h2>Get the next brief by email</h2><p>One email when something new is published.</p><form action="https://marketbriefdaily.substack.com/subscribe" method="get" target="_blank"><input type="email" name="email" placeholder="Email address" aria-label="Email address" required><button type="submit">Subscribe</button></form><small>Delivered by Substack. Unsubscribe at any time.</small></div></section>'''
open("/tmp/build/posts.html","w").write(shell("The brief","Shorter notes on markets and macro from The Market Brief Daily: the mechanism first, then what to watch.",idx,"posts"))
print([ (p["slug"][:20],len(p["body"])) for p in posts])
