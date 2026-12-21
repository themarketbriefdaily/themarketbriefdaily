"""Synchronize the static website's global shell from one navigation manifest.

Run from any directory: python scripts/sync_site_shell.py
Contextual lesson, portfolio and terminal navigation is intentionally retained.
"""
from pathlib import Path
from html.parser import HTMLParser
from html import escape
import json,re

ROOT=Path(__file__).resolve().parents[1]
CONFIG=json.loads((ROOT/'config/site-navigation.json').read_text(encoding='utf-8-sig'))
VOID={'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}
class Node:
 def __init__(self,tag,attrs,start,parent):
  self.tag=tag;self.attrs=dict(attrs);self.start=start;self.end=None;self.parent=parent
 @property
 def classes(self):return set(self.attrs.get('class','').split())
class Ranges(HTMLParser):
 def __init__(self,text):
  super().__init__(convert_charrefs=False);self.text=text;self.lines=[0];self.stack=[];self.nodes=[]
  for m in re.finditer('\n',text):self.lines.append(m.end())
  self.feed(text)
 def char_offset(self):
  line,col=self.getpos();return self.lines[line-1]+col
 def handle_starttag(self,tag,attrs):
  n=Node(tag,attrs,self.char_offset(),self.stack[-1] if self.stack else None);self.nodes.append(n)
  if tag not in VOID:self.stack.append(n)
  else:n.end=n.start+len(self.get_starttag_text())
 def handle_startendtag(self,tag,attrs):
  n=Node(tag,attrs,self.char_offset(),self.stack[-1] if self.stack else None);n.end=n.start+len(self.get_starttag_text());self.nodes.append(n)
 def handle_endtag(self,tag):
  for i in range(len(self.stack)-1,-1,-1):
   if self.stack[i].tag==tag:
    end=self.text.find('>',self.char_offset())+1
    for n in self.stack[i:]:n.end=end
    del self.stack[i:];return

def section(url):
 if url=='/investment-hub.html':return 'hub'
 if url in ['/','/index.html','/index-cinema.html']:return 'home'
 if url.startswith('/aurora/') or url=='/ai-hedge-fund.html':return 'aurora'
 if url.startswith('/courses/') or url.startswith('/education') or url=='/glossary.html':return 'education'
 if url.startswith('/funds/') or url=='/investments.html':return 'investment'
 if url.startswith('/quant/') or url in ['/investment-research.html','/strategies.html','/ai-research.html']:return 'investment'
 if url.startswith('/posts') or url in ['/reports.html','/methodology.html']:return 'research'
 if url in ['/about.html','/contact.html'] or url.startswith('/project-'):return 'about'
 return None

def links(items,url,active=True):
 result=[]
 for item in items:
  current=active and item.get('section')==section(url)
  exact=item['href']==url or (url=='/index.html' and item['href']=='/')
  attrs=(' class="is-active" aria-current="'+('page' if exact else 'true')+'"') if current else ''
  ext=' target="_blank" rel="noopener noreferrer"' if item['href'].startswith('https://') else ''
  result.append('<a href="'+escape(item['href'],quote=True)+'"'+attrs+ext+'>'+escape(item['label'])+'</a>')
 return ''.join(result)

def mobile(url):
 return '<div id="mbd-mobile-navigation" class="mbd-mobile-nav" hidden><nav aria-label="Mobile navigation">'+links(CONFIG['primary'],url)+'<a class="mbd-mobile-substack" href="https://marketbriefdaily.substack.com" target="_blank" rel="noopener noreferrer">Substack ↗</a></nav></div>'
def toggle():
 return '<button type="button" class="mbd-menu-toggle" aria-label="Open site menu" aria-controls="mbd-mobile-navigation" aria-expanded="false"><span aria-hidden="true">☰</span><span>Menu</span></button>'
def header(url):
 return '<!-- MBD:SITE-HEADER -->\n<header class="mbd-site-header" id="header"><div class="mbd-header-inner"><a class="mbd-brand" href="/" aria-label="The Market Brief Daily — Home"><img src="/assets/mbd-monogram.svg" alt="" width="28" height="28"><span>The Market Brief Daily</span></a><nav class="mbd-primary-nav" aria-label="Primary navigation">'+links(CONFIG['primary'],url)+'</nav><a class="mbd-substack" href="https://marketbriefdaily.substack.com" target="_blank" rel="noopener noreferrer">Substack ↗</a>'+toggle()+'</div></header>'+mobile(url)+'\n<!-- /MBD:SITE-HEADER -->'
def footer(url,aurora=False):
 brand='<a href="/" class="mbd-footer-brand">The Market<br>Brief Daily.</a><p>Independent research and finance education.<br>A portfolio by Karlo Weeks.</p>'
 if aurora and url!='/index.html':brand='<a href="#experience" class="mbd-footer-brand">ΛURORA</a><p>A project by Karlo Weeks.<br>The Market Brief Daily.</p><div class="mbd-project-links"><a href="#experience">Back to the sculpture ↑</a><button type="button" data-chapter="risk">Risk framework ↗</button></div>'
 return '<!-- MBD:SITE-FOOTER -->\n<footer class="mbd-site-footer'+(' mbd-footer-aurora' if aurora else '')+'" role="contentinfo"><div class="mbd-footer-inner"><div class="mbd-footer-top"><div>'+brand+'</div><div><h2>Explore</h2><nav class="mbd-footer-primary" aria-label="Footer navigation">'+links(CONFIG['primary'],url)+'</nav></div><div><h2>Resources &amp; contact</h2><nav class="mbd-footer-resources" aria-label="Resources">'+links(CONFIG['resources'],url,False)+'</nav></div></div><div class="mbd-footer-bottom"><span>© 2026 The Market Brief Daily. Educational research only; not investment advice. No client capital managed.</span><a href="/disclaimer.html">Full disclaimer</a></div></div></footer>\n<!-- /MBD:SITE-FOOTER -->'

def loader():
 return '<!-- MBD:SITE-LOADER -->\n<div id="mbd-loader"><canvas aria-hidden="true"></canvas><div class="mbd-intro-shade" aria-hidden="true"></div><div class="mbd-intro-meta" aria-hidden="true"><span class="mbd-intro-mark">MB</span><span>INDEPENDENT RESEARCH / LONDON</span></div><div class="mbd-intro-centre" aria-hidden="true"><span class="mbd-intro-title" data-loader-name>THE MARKET BRIEF DAILY</span><span class="mbd-intro-caption">MARKETS · RESEARCH · PERSPECTIVE</span></div><div class="mbd-intro-footer"><span aria-hidden="true">THE MARKET BRIEF DAILY / KARLO WEEKS</span><button type="button" aria-label="Skip loading introduction">Enter site ↗</button></div></div>\n<!-- /MBD:SITE-LOADER -->'

def sync(path):
 text=path.read_text(encoding='utf-8-sig');url='/'+path.relative_to(ROOT).as_posix()
 if '<body' not in text.lower() or '<head' not in text.lower() or re.search(r'http-equiv=[\"\']refresh',text,re.I):return None
 if url=='/INVESTMENTS_SNIPPET.html':return None
 orbit='orbit-home' in text
 aurora=url.startswith('/aurora/') or orbit
 if aurora and not orbit:url='/aurora/'
 # Remove previous generated shell atomically, allowing repeated deterministic runs.
 text=re.sub(r'\n?<!-- MBD:SITE-HEADER -->.*?<!-- /MBD:SITE-HEADER -->','',text,flags=re.S)
 text=re.sub(r'<!-- MBD:SITE-FOOTER -->.*?<!-- /MBD:SITE-FOOTER -->\n?','',text,flags=re.S)
 text=re.sub(r'\n?<!-- MBD:SITE-LOADER -->.*?<!-- /MBD:SITE-LOADER -->\n?','',text,flags=re.S)
 text=re.sub(r'<link\b[^>]*href=[\"\']/assets/site-loader\.css[^>]*>','',text)
 text=re.sub(r'<script\b[^>]*src=[\"\']/assets/site-loader\.js[^>]*>\s*</script>\n?','',text)
 text=re.sub(r'<link\b[^>]*href=[\"\']/assets/site-shell\.css[^>]*>','',text)
 text=re.sub(r'<script\b[^>]*src=[\"\']/assets/site-shell\.js[^>]*>\s*</script>\n?','',text)
 text=re.sub(r'<link\b[^>]*href=[\"\']/assets/site-transitions\.css[^>]*>','',text)
 text=re.sub(r'<script\b[^>]*src=[\"\']/assets/site-transitions\.js[^>]*>\s*</script>\n?','',text)
 text=re.sub(r'(<body\b[^>]*>)\s*',r'\1',text,count=1,flags=re.I)
 parsed=Ranges(text);changes=[]
 heads=[n for n in parsed.nodes if n.tag=='header' and n.classes&{'tbp-header','site-header','topbar','mbd-site-header'}]
 legacy_fixed=bool(heads and 'tbp-header' in heads[0].classes) or 'mbd-shell-fixed' in text
 for n in heads:
  if n.end:changes.append((n.start,n.end,''))
 for n in parsed.nodes:
  if 'tbp-mobile-menu' in n.classes and n.end:changes.append((n.start,n.end,''))
  if n.tag=='footer' and n.classes and not n.classes&{'course-foot','fund-disclaimer','scene-controls'} and n.end:changes.append((n.start,n.end,''))
 if aurora:
  nav=next(n for n in parsed.nodes if n.tag=='nav' and n.attrs.get('id')=='chapters')
  # These markers make the custom AURORA masthead's global menu idempotent.
  content='<nav aria-label="Primary navigation" id="chapters" class="site-nav mbd-aurora-nav">'+links(CONFIG['primary'],url)+'</nav>'
  changes.append((nav.start,nav.end,content))
  for n in parsed.nodes:
   if 'mbd-menu-toggle' in n.classes or n.attrs.get('id')=='mbd-mobile-navigation':
    if n.end:changes.append((n.start,n.end,''))
 for start,end,replacement in sorted(changes,reverse=True):text=text[:start]+replacement+text[end:]
 body=re.search(r'<body\b[^>]*>',text,re.I)
 tag=body.group();classes=re.search(r'class=[\"\']([^\"\']*)[\"\']',tag)
 values=classes.group(1).split() if classes else []
 values=[x for x in values if x not in ['mbd-shell','mbd-shell-flow','mbd-shell-fixed','mbd-shell-aurora']]+['mbd-shell',('mbd-shell-fixed' if legacy_fixed else 'mbd-shell-flow')]
 if aurora:values=[x for x in values if x not in ['mbd-shell-flow','mbd-shell-fixed']]+['mbd-shell-aurora']
 if classes:tag=tag[:classes.start(1)]+' '.join(dict.fromkeys(values))+tag[classes.end(1):]
 else:tag=tag[:-1]+' class="'+' '.join(values)+'">'
 text=text[:body.start()]+tag+text[body.end():]
 if aurora:
  text=re.sub(r'(<nav\b[^>]*id="chapters".*?</nav>)',lambda m:m.group(1)+toggle(),text,count=1,flags=re.S)
  # Mobile menu remains inside the full-screen AURORA introduction.
  m=re.search(r'</header>',text);text=text[:m.end()]+mobile(url)+text[m.end():]
 else:
  b=re.search(r'<body\b[^>]*>',text,re.I);text=text[:b.end()]+'\n'+header(url)+text[b.end():]
 text=text.replace('</head>','<link rel="stylesheet" href="/assets/site-shell.css?v=aurora-integration-1"><script src="/assets/site-shell.js?v=aurora-integration-1" defer></script>\n</head>',1)
 # Synchronous tiny bootstrap applies the overlay class before the first body paint.
 text=text.replace('</head>','<link rel="stylesheet" href="/assets/site-transitions.css?v=2"><script src="/assets/site-transitions.js?v=2"></script>\n<link rel="stylesheet" href="/assets/site-loader.css?v=4"><script src="/assets/site-loader.js?v=4"></script>\n</head>',1)
 b=re.search(r'<body\b[^>]*>',text,re.I);text=text[:b.end()]+'\n'+loader()+text[b.end():]
 before,after=text.rsplit('</body>',1)
 text=before+footer(url,aurora)+'\n</body>'+after
 text=re.sub(r'(?m)^[ \t]+$','',text)
 if text!=path.read_text(encoding='utf-8-sig'):path.write_text(text,encoding='utf-8')
 return {'path':path.relative_to(ROOT).as_posix(),'section':section(url),'aurora':aurora}

def pages():
 for p in sorted(ROOT.glob('*.html')):yield p
 for folder in ['courses','funds','posts','quant','tools','aurora']:
  for p in sorted((ROOT/folder).rglob('*.html')):yield p
if __name__=='__main__':
 updated=[r for p in pages() if (r:=sync(p))]
 print('Synchronized global navigation and footer on',len(updated),'pages.')
 (ROOT/'docs/site-shell-pages.json').write_text(json.dumps(updated,indent=2)+'\n',encoding='utf-8')
