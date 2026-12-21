import re,glob,json,html
P='/tmp/site/assets/courses-data.js'
def lessons_info():
    info={}
    for f in glob.glob('/tmp/build/courses/*-[0-9][0-9]-*.html'):
        t=open(f).read()
        m=re.search(r'data-course="([^"]+)" data-lesson="(\d+)"',t)
        if not m: continue
        c,n=m.groups()
        topics=re.findall(r'<div class="toc-grid">(.*?)</div></details>',t,re.S)
        tl=[(a,l) for a,l in re.findall(r'<a href="#([^"]+)">(.*?)</a>',topics[0])] if topics else []
        tl=[x for x in tl if x[0]!='check']
        summ=re.search(r'<p class="summary">(.*?)</p>',t,re.S).group(1)
        info[(c,n)]=dict(url='/courses/'+f.split('/')[-1],topics=tl,summary=re.sub(r'\s+',' ',summ).strip())
    return info
def patch():
    s=open(P).read(); info=lessons_info()
    for (c,n),d in info.items():
        # find within course block
        i=s.index("'%s': {"%c); j=s.find("\n    '",i+5); j=len(s) if j<0 else j
        blk=s[i:j]
        m=re.search(r"\{ n: '%s', title: ('[^']*'|\"[^\"]*\"), cfa: '([^']+)', built: false \}"%n,blk)
        if not m: continue
        tp=',\n'.join("            { a: '%s', t: '%s' }"%(a,l.replace("'","\\'")) for a,l in d['topics'])
        new="{ n: '%s', title: %s, cfa: '%s', built: true,\n          url: '%s',\n          topics: [\n%s\n          ] }"%(n,m.group(1),m.group(2),d['url'],tp)
        blk=blk.replace(m.group(0),new); s=s[:i]+blk+s[j:]
    open(P,'w').write(s); return info
if __name__=='__main__': print(len(patch()))
