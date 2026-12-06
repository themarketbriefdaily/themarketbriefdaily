import re,sys
sys.path.insert(0,'/tmp/build')
from course_port import HDR,FOOT
OBS='''<script>if(window.IntersectionObserver){var ms=document.querySelectorAll('.module'),nl=document.querySelectorAll('.module-nav a'),io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){nl.forEach(function(a){a.classList.remove('active')});var a=document.querySelector('.module-nav a[href="#'+e.target.id+'"]');if(a)a.classList.add('active')}})},{rootMargin:'-15% 0px -75% 0px'});ms.forEach(function(m){io.observe(m)})}</script>'''
def port(src,dst):
    t=open('/tmp/primersrc/'+src,errors='ignore').read()
    title=re.search(r'<title>(.*?)</title>',t,re.S).group(1)
    desc=re.search(r'<meta name="description" content="(.*?)"',t,re.S).group(1)
    m=t[t.index('<main'):t.index('</main>')]
    m=m[m.index('>')+1:]
    m=m.replace('class="hero"','class="phero"').replace('href="education-library.html"','href="/education-library.html"')
    m=re.sub(r'<script.*?</script>','',m,flags=re.S)
    head=f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Schibsted+Grotesk:wght@400..800&family=Newsreader:opsz,wght@6..72,400..600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/mbd.css?v=2">
<link rel="stylesheet" href="/assets/mbd-primer.css?v=1">
<link rel="icon" href="/assets/favicon.svg">
<script>MathJax={{tex:{{inlineMath:[['\\\\(','\\\\)']],displayMath:[['$$','$$'],['\\\\[','\\\\]']]}}}};</script>
<script src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-mml-chtml.js" async></script>
</head>
<body>
'''
    open('/tmp/build/'+dst,'w').write(head+HDR+'<main id="main" class="pp">'+m+'</main>'+FOOT+OBS+'</body></html>')
if __name__=='__main__':
    for f in sys.argv[1:]: port(f+'.html',f+'.html');print(f)
