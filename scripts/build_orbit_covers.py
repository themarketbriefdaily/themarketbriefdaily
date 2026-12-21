from pathlib import Path
import json,re,base64,math
R=Path.cwd(); out=R/'assets/orbit';out.mkdir(exist_ok=True)
cards=[
 ('investment-research','Investment Research','Portfolios. Systematic strategies.','/investment-research.html','canary-wharf.jpg','#ffbd35','#ff7238'),
 ('newsletter','Newsletter','Market commentary & independent analysis.','/posts.html','hero-london-aerial.jpg','#4dd5ff','#6a5eff'),
 ('aurora','AURORA','The architecture behind the research.','/aurora/','trading-screens.jpg','#ff68d9','#8855ff'),
 ('education','Education','Build your understanding of finance.','/education.html','library-research.jpg','#dfff72','#22cab0'),
 ('karlo','Karlo','The person behind The Market Brief Daily.','/about.html','glass-tower.jpg','#6ba8ff','#73f0ff')]
manifest=[]
for i,(id,title,sub,href,photo,a,b) in enumerate(cards):
 title_size=106 if id=="investment-research" else 130
 data=base64.b64encode((R/'assets/images'/photo).read_bytes()).decode()
 # Original editorial artwork, built around existing site photography.
 circles=''.join(f'<circle cx="{1120+math.sin(j*.68)*270:.0f}" cy="{470+math.cos(j*.68)*270:.0f}" r="{150+j*14}" fill="none" stroke="{a}" stroke-opacity=".28" stroke-width="2"/>' for j in range(9))
 art=f'''<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="1000" viewBox="0 0 1600 1000"><defs><linearGradient id="color" x2="1" y2="1"><stop stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient><linearGradient id="shade" x2="1" y2=".2"><stop stop-color="#041323" stop-opacity=".2"/><stop offset="1" stop-color="#021024" stop-opacity=".02"/></linearGradient><linearGradient id="bottom" x2="0" y2="1"><stop offset=".4" stop-color="#050a18" stop-opacity="0"/><stop offset="1" stop-color="#050a18" stop-opacity=".92"/></linearGradient></defs><rect width="1600" height="1000" fill="url(#color)"/><image href="data:image/jpeg;base64,{data}" width="1600" height="1000" preserveAspectRatio="xMidYMid slice" opacity=".8"/><rect width="1600" height="1000" fill="url(#color)" opacity=".27"/><rect width="1600" height="1000" fill="url(#shade)"/>{circles}<path d="M0 700L1600 240M0 750L1600 290" stroke="white" opacity=".25"/><rect width="1600" height="1000" fill="url(#bottom)"/><text x="65" y="94" fill="white" font-family="Arial, sans-serif" font-size="23" letter-spacing="6">THE MARKET BRIEF DAILY</text><rect x="1370" y="52" width="170" height="46" rx="23" fill="white" fill-opacity=".15" stroke="white" stroke-opacity=".6"/><text x="1455" y="83" text-anchor="middle" fill="white" font-family="monospace" font-size="22">0{i+1} / 05</text><text x="62" y="802" fill="white" font-family="Arial, sans-serif" font-size="{title_size}" font-weight="600" letter-spacing="-7">{title}</text><text x="70" y="873" fill="white" font-family="Arial, sans-serif" font-size="30">{sub.replace('&','&amp;')}</text><path d="M1445 820h60m-22-22l22 22-22 22" fill="none" stroke="white" stroke-width="4"/><text x="70" y="951" fill="white" fill-opacity=".7" font-family="monospace" font-size="17" letter-spacing="3">INDEPENDENT RESEARCH / KARLO WEEKS</text></svg>'''
 (out/f'{id}.svg').write_text(art,encoding='utf-8')
 manifest.append(dict(id=id,title=title,description=sub,href=href,image=f'/assets/orbit/{id}.svg',color=a))
(out/'cards.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
