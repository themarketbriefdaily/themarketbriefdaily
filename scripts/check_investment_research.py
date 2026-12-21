"""Public gallery integration: genuine destinations and a safe, isolated visual."""
from pathlib import Path
from html.parser import HTMLParser
from collections import Counter
from urllib.parse import urlsplit
import json,subprocess
ROOT=Path(__file__).resolve().parents[1]
class Page(HTMLParser):
 def __init__(self):super().__init__();self.links=[];self.ids=[];self.categories=[]
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if 'id' in a:self.ids.append(a['id'])
  if 'data-category' in a:self.categories.append(a['data-category'])
  if tag in {'a','script','link','img'}:self.links.append(a.get('href') or a.get('src'))
page=Page();page.feed((ROOT/'investment-research.html').read_text(encoding='utf-8'))
assert len(page.ids)==len(set(page.ids)), 'Duplicate IDs'
assert Counter(page.categories)=={'construction':4,'systematic':4}
for anchor in ['section-orbit','ir-section-orbit','research-approaches','research-library','ir-aurora','neural-canvas','network-pause']:
 assert anchor in page.ids,anchor
personal=(ROOT/'about.html').read_text(encoding='utf-8')
for project in ['/project-shell.html','/project-harbour.html','/project-regimes.html']:
 assert project not in page.links,('Independent project still in investment collection',project)
 assert 'href="'+project+'"' in personal,('Missing from Karlo',project)
for href in page.links:
 if not href or urlsplit(href).scheme:continue
 u=urlsplit(href)
 if not u.path:assert u.fragment in page.ids;continue
 path=ROOT/u.path.lstrip('/')
 if path.is_dir():path=path/'index.html'
 assert path.is_file(),href
 if u.fragment:assert 'id="'+u.fragment+'"' in path.read_text(encoding='utf-8-sig'),href
config=json.loads((ROOT/'config/site-navigation.json').read_text(encoding='utf-8'))
assert [x['label'] for x in config['primary']]==['Home','Investment Research','Newsletter','AURORA','Education','Karlo']
scene=(ROOT/'assets/investment-studio.js').read_text(encoding='utf-8')
assert not any(s in scene for s in ['fetch(','localStorage','WebSocket','api_key','holdout'])
for name in ['investment-research.js','investment-studio.js','investment-monogram.js','investment-section-orbit.js']:
 result=subprocess.run(['node','--input-type=module','--check'],input=(ROOT/'assets'/name).read_bytes(),capture_output=True)
 assert result.returncode==0,result.stderr.decode()
assert all((ROOT/name).is_file() for name in ['investments.html','strategies.html','ai-research.html','quant/index.html'])
assert all((ROOT/'assets/investment-art'/name).is_file() for name in ['portfolio-construction.png','systematic-strategies.png','vp-macd.png','aurora-network.png'])
print('PASS: 8 portfolio/strategy routes, two categories, independent case studies on Karlo, valid assets, preserved archives and isolated visual modules.')
