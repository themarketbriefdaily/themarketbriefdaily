"""Update the maintainable page builder; do not change research case contents."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
p=ROOT/'scripts/build_karlo_pages.py';s=p.read_text(encoding='utf-8')
s=s.replace(" suffix='The Market Brief Daily' if title=='Karlo Weeks' else 'Karlo Weeks'", " suffix='The Market Brief Daily' if title=='Karlo Weeks' else 'Karlo Weeks'\n profile_css='<link rel=\"stylesheet\" href=\"/assets/karlo-editorial.css?v=2\">' if title=='Karlo Weeks' else ''\n profile_class=' karlo-editorial' if title=='Karlo Weeks' else ''")
s=s.replace('<link rel="stylesheet" href="/assets/karlo.css?v=1"></head><body class="karlo-page">','<link rel="stylesheet" href="/assets/karlo.css?v=1">{profile_css}</head><body class="karlo-page{profile_class}">')
start=s.index('def card(');end=s.index('cards=[',start)
s=s[:start]+r'''def card(n,title,category,tag,kind,body,tags,links):
 primary=links[0][1]
 actions=''.join(f'<a href="{u}" '+('download' if u.endswith(('.pdf','.xlsx')) else '')+'>'+l+'</a>' for l,u in links)
 return f'<article class="ke-work" id="work-{n:02d}" data-project-category="{category}"><span class="ke-work-number">{n:02d}.</span><div class="ke-work-main"><span class="ke-work-category">{escape(tag)}</span><h3><a href="{primary}">{title} <span aria-hidden="true">↗</span></a></h3><p>{body}</p><div class="ke-work-tags">'+''.join('<span>'+t+'</span>' for t in tags)+f'</div><div class="ke-work-links">{actions}</div></div><a class="ke-work-image" href="{primary}" tabindex="-1" aria-hidden="true"><img src="/assets/karlo/{kind}.svg" alt="" loading="lazy" width="960" height="480"><span>{escape(tag)}</span></a></article>'

'''+s[end:]
start=s.index("main='''");end=s.index("(ROOT/'about.html').write_text",start)
s=s[:start]+r'''portrait_file=next((ROOT/'assets/karlo'/name for name in ['portrait.webp','portrait.jpg','portrait.png'] if (ROOT/'assets/karlo'/name).is_file()),None)
if portrait_file:
 portrait='<figure class="ke-portrait"><div class="ke-portrait-inner"><img src="/assets/karlo/'+portrait_file.name+'" alt="Karlo Weeks" width="640" height="760" fetchpriority="high"></div><figcaption><span>KARLO WEEKS</span><span>LONDON, UK</span></figcaption></figure>'
else:
 portrait='<figure class="ke-portrait"><div class="ke-profile-art" aria-hidden="true"><span>KW</span></div><figcaption><span>KARLO WEEKS</span><span>RESEARCH / ANALYSIS</span></figcaption></figure>'
main=(ROOT/'assets/karlo/profile-body.html').read_text(encoding='utf-8').replace('{{PROJECTS}}',''.join(cards)).replace('{{PORTRAIT}}',portrait)+'</body></html>'
'''+s[end:]
p.write_text(s,encoding='utf-8')
print('Updated personal page builder: editorial layout, verified profile, SRM consulting and original project index.')
