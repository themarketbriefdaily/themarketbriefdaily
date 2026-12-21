import re,glob,datetime
B='https://themarketbriefdaily.com'
files=[f for f in glob.glob('/tmp/build/*.html')+glob.glob('/tmp/build/courses/*.html')+glob.glob('/tmp/build/tools/*.html')+glob.glob('/tmp/build/posts/*.html')+glob.glob('/tmp/build/quant/*.html')]
urls=[]
for f in sorted(files):
    t=open(f,errors='ignore').read()
    if 'http-equiv="refresh"' in t: continue
    rel=f.replace('/tmp/build/','')
    url=B+('/' if rel=='index.html' else '/'+rel)
    title=re.search(r'<title>(.*?)</title>',t,re.S).group(1).strip()
    m=re.search(r'<meta name="description" content="(.*?)"',t,re.S);desc=m.group(1) if m else ''
    tags=f'<link rel="canonical" href="{url}">' if 'rel="canonical"' not in t else ''
    if 'og:title' not in t:
        tags+=f'<meta property="og:type" content="website"><meta property="og:site_name" content="The Market Brief Daily"><meta property="og:title" content="{title}"><meta property="og:description" content="{desc}"><meta property="og:url" content="{url}"><meta property="og:image" content="{B}/assets/og-image.png"><meta name="twitter:card" content="summary_large_image">'
    if tags:
        t=t.replace('</head>',tags+'</head>',1);open(f,'w').write(t)
    pr='1.0' if rel=='index.html' else '0.9' if rel in('research.html','education.html') else '0.7' if '/' not in rel else '0.6'
    urls.append((url,pr))
sm='<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join(f'  <url><loc>{u}</loc><lastmod>2026-12-06</lastmod><priority>{p}</priority></url>\n' for u,p in urls)+'</urlset>\n'
open('/tmp/build/sitemap.xml','w').write(sm);open('/tmp/site/sitemap.xml','w').write(sm);print(len(urls))
