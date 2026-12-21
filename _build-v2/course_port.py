import re,glob,os,sys
HOME=open("/tmp/build/index.html").read()
HDR=HOME[HOME.index('<a class="vh"'):HOME.index("<main")]
HDR=HDR.replace('<a href="/education.html">Education</a>','<a href="/education.html" aria-current="page">Education</a>').replace('href="#institutional"','href="mailto:karlo.weeks@gmail.com?subject=MBD%20access"')
FOOT=HOME[HOME.index("<footer>"):HOME.index("<script>")]
def port(src,dst):
    t=open(src,errors='ignore').read()
    title=re.search(r'<title>(.*?)</title>',t,re.S).group(1)
    desc=re.search(r'<meta name="description" content="(.*?)"',t,re.S).group(1)
    body_attrs=re.search(r'<body class="([^"]*)"([^>]*)>',t)
    cls=[c for c in body_attrs.group(1).split() if not c.startswith('acc-') and not c.startswith('mbd-shell')]
    mid=t[t.index('<!-- /MBD:SITE-HEADER -->')+len('<!-- /MBD:SITE-HEADER -->'):t.index('<!-- MBD:SITE-FOOTER -->')]
    mid=re.sub(r'<script src="/assets/(site-|mbd-shell)[^>]*></script>','',mid)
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
<link rel="stylesheet" href="/assets/course.css">
<link rel="stylesheet" href="/assets/mbd-course.css?v=2">
<link rel="icon" href="/assets/favicon.svg">
<script>MathJax={{tex:{{inlineMath:[['\\\\(','\\\\)']],displayMath:[['$$','$$'],['\\\\[','\\\\]']]}},svg:{{fontCache:'global'}}}};</script>
<script src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-mml-chtml.js" async></script>
</head>
'''
    body=f'<body class="{" ".join(cls)}"{body_attrs.group(2)}>\n'+HDR+mid+FOOT+'\n</body>\n</html>\n'
    os.makedirs(os.path.dirname(dst),exist_ok=True)
    open(dst,'w').write(head+body)
if __name__=="__main__":
    for f in sorted(glob.glob('/tmp/coursesrc/*.html')):
        port(f,'/tmp/build/courses/'+os.path.basename(f))
    print(len(glob.glob('/tmp/build/courses/*.html')))
