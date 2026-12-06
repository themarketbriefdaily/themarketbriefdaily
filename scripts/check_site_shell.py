"""Regression checks for the static AURORA integration and shared navigation."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit,unquote
import hashlib,json,re,subprocess
from sync_site_shell import ROOT,Ranges,CONFIG

class Links(HTMLParser):
 def __init__(self):super().__init__();self.stack=[];self.groups={};self.ids=set()
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if 'id' in a:self.ids.add(a['id'])
  if tag=='nav':self.stack.append(a.get('aria-label',''))
  if tag=='a' and self.stack:self.groups.setdefault(self.stack[-1],[]).append(a.get('href'))
 def handle_endtag(self,tag):
  if tag=='nav' and self.stack:self.stack.pop()

pages=json.loads((ROOT/'docs/site-shell-pages.json').read_text(encoding='utf-8'))
expected=[x['href'] for x in CONFIG['primary']]
for row in pages:
 p=ROOT/row['path'];s=p.read_text(encoding='utf-8');parsed=Links();parsed.feed(s)
 assert parsed.groups['Primary navigation']==expected,p
 assert parsed.groups['Mobile navigation']==expected+['https://marketbriefdaily.substack.com'],p
 assert parsed.groups.get('Footer navigation')==expected,(p,parsed.groups.keys())
 assert s.count('id="mbd-mobile-navigation"')==1,p
 assert s.count('class="mbd-site-footer')==1,p
 assert s.count('/assets/site-shell.js?')==1,p
 assert s.count('id="mbd-loader"')==1,p
 assert s.count('/assets/site-loader.js?')==1,p
 assert s.count('/assets/site-loader.css?')==1,p
 assert s.count('/assets/site-transitions.js?')==1,p
 assert s.count('/assets/site-transitions.css?')==1,p
 assert s.index('/assets/site-transitions.js?')<s.index('/assets/site-loader.js?'),p
 if not row['aurora'] and row['path'] not in {'investment-hub.html','investment-research.html','strategies.html','about.html','project-unilever.html','project-shell.html','project-harbour.html','project-regimes.html'}:
  original=subprocess.check_output(['git','show','HEAD:'+row['path']],cwd=ROOT).decode('utf-8-sig')
  # Main content, lesson navigation and portfolio context must be byte-for-byte retained.
  for n in Ranges(original).nodes:
   if n.end and (n.tag=='main' or n.classes&{'course-foot','fund-disclaimer','fund-nav','curric'}):
    assert re.sub(r'\s+',' ',original[n.start:n.end]).strip() in re.sub(r'\s+',' ',s),('Content changed',p,n.tag,n.classes)
for item in CONFIG['primary']+CONFIG['resources']:
 u=urlsplit(item['href'])
 if u.scheme:continue
 path=ROOT/unquote(u.path.lstrip('/'))
 if path.is_dir():path=path/'index.html'
 assert path.is_file(),item
 if u.fragment:
  parsed=Links();parsed.feed(path.read_text(encoding='utf-8-sig'));assert u.fragment in parsed.ids,item
s=(ROOT/'aurora/index.html').read_text(encoding='utf-8')
for id in ['roughness','noise-scale','pause','keyboard-note','stage','project-dialog']:
 assert f'id="{id}"' in s,id
assert s.index('class="scene-controls"')<s.index('</main>')
for file in ['scene.js','studio.js','reference-material.js','neural.js','research.js']:
 text=(ROOT/'aurora'/file).read_text(encoding='utf-8')
 for ref in re.findall(r"(?:from\s*|import\s*)['\"](\./[^'\"]+)['\"]",text):assert (ROOT/'aurora'/urlsplit(ref).path).is_file(),ref
for ref in re.findall(r'(?:src|href)=[\"\'](\./[^\"\']+)',s):
 assert (ROOT/'aurora'/urlsplit(ref).path).exists(),ref
assert '/aurora/' in (ROOT/'ai-hedge-fund.html').read_text(encoding='utf-8')
before={r['path']:hashlib.sha256((ROOT/r['path']).read_bytes()).hexdigest() for r in pages}
subprocess.run(['python',str(ROOT/'scripts/sync_site_shell.py')],cwd=ROOT,check=True)
assert all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in before.items()),'Not idempotent'
print(f'PASS: {len(pages)} pages; desktop/mobile/footer links, preserved main content and contextual menus, destinations, sculpture controls, module imports, legacy redirect and repeat generation.')
