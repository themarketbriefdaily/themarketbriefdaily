from pathlib import Path
from html.parser import HTMLParser
import zipfile,xml.etree.ElementTree as E,json
class Scan(HTMLParser):
 def __init__(self):super().__init__();self.title=False;self.skip=0;self.name='';self.links=[];self.images=[];self.text=[]
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=='title':self.title=True
  if tag in ['style','script']:self.skip+=1
  if tag=='link':self.links.append(a)
  if tag=='img':self.images.append({k:v for k,v in a.items()if k in ['src','alt','data-src']})
 def handle_endtag(self,tag):
  if tag=='title':self.title=False
  if tag in ['script','style']:self.skip=max(0,self.skip-1)
 def handle_data(self,data):
  if self.title:self.name+=data
  if not self.skip and data.strip():self.text.append(data.strip())
for folder in ['dc83377a-fc95-42dc-b648-e30318fe4bd9','8cbf8dc7-8a90-4997-9662-932b89352e50','d854b255-00ff-4aa6-9756-bcfbbdb661cf']:
 p=Path('C:/Users/karlo/.codex/attachments')/folder/'Pasted text.txt';s=Scan();s.feed(p.read_text(encoding='utf-8'))
 print(json.dumps({'reference':folder,'title':s.name,'links':s.links[:8],'images':s.images[:6],'body':' / '.join(s.text)[:4200]},ensure_ascii=False))
for p in [Path('C:/Users/karlo/OneDrive/Documents/CV 2026.docx'),Path('C:/Users/karlo/OneDrive/Documents/Karlo Weeks.docx')]:
 with zipfile.ZipFile(p) as z:
  print('CV media',p.name,[n for n in z.namelist()if n.startswith('word/media/')])
  if p.name=='CV 2026.docx':
   r=E.fromstring(z.read('word/document.xml'));ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
   text=[''.join(n.text or ''for n in p.findall('.//w:t',ns))for p in r.findall('.//w:p',ns)]
   print('\n'.join(x for x in text if not any(t in x for t in ['@','+44','linkedin.com']))[:14000])
