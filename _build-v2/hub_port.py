import re,sys
sys.path.insert(0,'/tmp/build')
from course_port import HDR,FOOT
t=open('/tmp/primersrc/education-library.html',errors='ignore').read()
title=re.search(r'<title>(.*?)</title>',t,re.S).group(1);desc=re.search(r'<meta name="description" content="(.*?)"',t,re.S).group(1)
m=t[t.index('<main'):t.index('</main>')];m=m[m.index('>')+1:].replace('class="hero"','class="phero"')
# topics: keep three that exist, link them; drop moved ones
m=re.sub(r'<article class="topic" data-search="personal finance.*?</article>\s*','',m,flags=re.S)
m=re.sub(r'<article class="topic" data-search="uk investing.*?</article>\s*','',m,flags=re.S)
m=re.sub(r'<article class="topic" data-search="pensions.*?</article>\s*','',m,flags=re.S)
for name,href in [('Financial Markets','/education-financial-markets.html'),('Investing','/education-investing.html'),('Asset Classes &amp; Types','/education-asset-classes-types.html')]:
    m=m.replace(f'<h3>{name}</h3>',f'<h3><a href="{href}">{name}</a></h3>')
rest=t[t.index('</main>')+7:].replace('roughly -15.8% price impact','roughly -16% price impact')
ov=rest[:rest.index('<script>')]
js=rest[rest.index('<script>'):rest.index('</script>',rest.index('<script>'))+9].replace('color:#1d4ed8','color:#0E3B30')
head=f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><meta name="description" content="{desc}">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Schibsted+Grotesk:wght@400..800&family=Newsreader:opsz,wght@6..72,400..600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/mbd.css?v=2"><link rel="stylesheet" href="/assets/mbd-hub.css?v=1"><link rel="icon" href="/assets/favicon.svg"></head><body>
'''
open('/tmp/build/education-library.html','w').write(head+HDR+'<main id="main" class="hubp">'+m+'</main>'+ov+FOOT+js+'</body></html>')
