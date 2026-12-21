import sys
from playwright.sync_api import sync_playwright
from PIL import Image
FONT_CSS="@font-face{font-family:'Schibsted Grotesk';src:url('http://localhost:8765/_fonts/schibsted-grotesk-latin-wght-normal.woff2') format('woff2');font-weight:400 900}@font-face{font-family:'Newsreader';src:url('http://localhost:8765/_fonts/newsreader-latin-standard-normal.woff2') format('woff2');font-weight:200 800}"
page,name=sys.argv[1],sys.argv[2]
with sync_playwright() as p:
    b=p.chromium.launch()
    for n,w in [("d",1440),("m",390)]:
        pg=b.new_page(viewport={"width":w,"height":900}); errs=[]
        pg.on("pageerror",lambda e2,e=errs:e.append(str(e2))); pg.on("console",lambda m,e=errs: e.append(m.text[:90]) if m.type=="error" and "fonts.g" not in m.text else None)
        pg.route("**/fonts.googleapis.com/**",lambda r:r.fulfill(status=200,content_type="text/css",body=FONT_CSS))
        pg.route("**/cdn.jsdelivr.net/npm/mathjax@3/**",lambda r:r.fulfill(path="/tmp/mj/node_modules/mathjax/es5/"+r.request.url.split("/es5/")[1].split("?")[0]))
        pg.goto("http://localhost:8765/"+page); pg.wait_for_timeout(2000)
        pg.evaluate("window.scrollTo(0,document.body.scrollHeight)"); pg.wait_for_timeout(700); pg.evaluate("window.scrollTo(0,0)"); pg.wait_for_timeout(900)
        ov=pg.evaluate("[...document.querySelectorAll('*')].filter(e=>e.getBoundingClientRect().right>innerWidth+1).map(e=>e.tagName+'.'+e.className).slice(0,5)")
        broken=pg.evaluate("[...document.images].filter(i=>i.complete&&i.naturalWidth==0).map(i=>i.getAttribute('src'))")
        print(n,"errors",errs,"overflow",ov,"broken imgs",broken)
        pg.screenshot(path=f"/tmp/{name}-{n}.png",full_page=True)
    b.close()
im=Image.open(f"/tmp/{name}-d.png").convert("RGB");w,h=im.size;im.resize((960,h*2//3)).save(f"/mnt/user-data/outputs/{name} - desktop.jpg",quality=82)
im=Image.open(f"/tmp/{name}-m.png").convert("RGB");w,h=im.size;im.crop((0,0,w,min(h,2600))).save(f"/mnt/user-data/outputs/{name} - phone.jpg",quality=82)
print(h)
