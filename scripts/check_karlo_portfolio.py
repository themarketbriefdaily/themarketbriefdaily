"""Verify public project links and cached model results, not trading infrastructure."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit,unquote
from urllib.request import urlopen
from xml.etree import ElementTree as ET
import zipfile,json,math
ROOT=Path(__file__).resolve().parents[1]
NS={'x':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
class Links(HTMLParser):
 def __init__(self):super().__init__();self.urls=[]
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  for key in ['href','src']:
   if key in a:self.urls.append(a[key])
pages=['about.html','project-shell.html','project-harbour.html','project-regimes.html']
downloads=set()
for page in pages:
 p=Links();p.feed((ROOT/page).read_text(encoding='utf-8'))
 for ref in p.urls:
  url=urlsplit(ref)
  if url.scheme or not url.path:continue
  target=ROOT/unquote(url.path.lstrip('/'))
  if target.is_dir():target=target/'index.html'
  assert target.is_file(),(page,ref)
  if target.suffix in ['.xlsx','.pdf']:downloads.add(target.relative_to(ROOT).as_posix())
assert len(downloads)==4
expected=json.loads((ROOT/'outputs/karlo-portfolio/results.json').read_text(encoding='utf-8'))
def values(name):
 with zipfile.ZipFile(ROOT/'research-downloads/karlo'/name) as z:
  sheets=[ET.fromstring(z.read(n))for n in z.namelist()if n.startswith('xl/worksheets/sheet')and n.endswith('.xml')]
  for sheet in sheets:
   for c in sheet.findall('.//x:c',NS):assert c.get('t')!='e',(name,c.attrib,ET.tostring(c))
  return {c.get('r'):c for c in sheets[0].findall('.//x:c',NS)}
def number(c):return float(c.find('x:v',NS).text)
dcf=values('shell-energy-dcf.xlsx');lbo=values('harbour-lbo.xlsx')
table_formula=dcf['D57'].find('x:f',NS)
assert table_formula is not None and table_formula.get('t')=='dataTable'
assert table_formula.get('ref')=='D57:H61' and table_formula.get('r1')=='C16' and table_formula.get('r2')=='C15'
for cells,cell,wanted in [(dcf,'C6',expected['dcf']['ev']),(dcf,'F59',expected['dcf']['ev']),(lbo,'C6',expected['lbo']['moic']),(lbo,'H6',expected['lbo']['irr']),(lbo,'H32',expected['lbo']['debt'])]:
 # Native Excel data-table children are owned by the top-left dataTable formula.
 if cell!='F59':assert cells[cell].find('x:f',NS) is not None,(cell,'formula missing')
 assert math.isclose(number(cells[cell]),wanted,rel_tol=1e-9),(cell,wanted)
assert math.isclose(number(lbo['C15']),0,abs_tol=1e-9)
assert math.isclose(number(lbo['C54']),0,abs_tol=1e-9)
for ref in downloads:
 with urlopen('http://127.0.0.1:4399/'+ref,timeout=10) as r:assert r.read()==(ROOT/ref).read_bytes(),ref
print('PASS: four pages with valid local links; four HTTP downloads match originals; exported formulas and cached DCF / sensitivity / LBO results reconcile; no Excel errors.')
