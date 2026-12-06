from pathlib import Path
from html.parser import HTMLParser
import json,subprocess,xml.etree.ElementTree as ET,re
root=Path.cwd();cards=json.loads((root/'assets/orbit/cards.json').read_text(encoding='utf-8'))
assert [c['title'] for c in cards]==['Investment Research','Newsletter','AURORA','Education','Karlo']
for card in cards:
 target=root/card['href'].lstrip('/')
 if target.is_dir():target=target/'index.html'
 assert target.is_file(),card
 image=root/card['image'].lstrip('/');ET.parse(image)
s=(root/'outputs/home-before-exchange-20261106/index.html').read_text(encoding='utf-8')
assert 'class="research-desk"' not in s
assert s.count('data-orbit-index=')==5
assert 'orbit-static-grid' in s and 'noscript' in s
for p in [root/'aurora/home-scene.js',root/'aurora/market-backdrop.js',root/'aurora/orbit-gallery.js',root/'assets/site-shell.js']:
 result=subprocess.run(['C:/Program Files/nodejs/node.exe','--input-type=module','--check'],input=p.read_bytes(),capture_output=True)
 assert result.returncode==0,(p,result.stderr.decode())
s=(root/'strategies.html').read_text(encoding='utf-8')
for href in ['/quant/','/quant/v5c.html','/quant/vp-macd.html','/aurora/']:
 assert f'href="{href}"' in s,href
assert 'id="research-dashboard"' in s
assert '/data/ai-research.json' in s
# Existing AI research and Quant entry pages stay available to incoming links.
assert (root/'ai-research.html').is_file() and (root/'quant/index.html').is_file()
print('PASS: Five artwork assets and routes, homepage scene and fallback, module syntax, merged research desks and preserved legacy URLs.')
