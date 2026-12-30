"""Home page: writes data/home.json (holdings, company dots, charts that change) and index.html.

Runs with the data updates (python scripts/build_home.py data) so the page stays current. A full run
(python scripts/build_home.py) also rebuilds index.html from the layout in scripts/home_layout.html."""
import bisect, datetime as DT, json, math, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
E0 = DT.date(1970, 1, 1)
dn = lambda s: (DT.date.fromisoformat(s) - E0).days
load = lambda f: json.loads((ROOT / "data" / f).read_text(encoding="utf-8"))
INK, MU, BL, SKY, CO, YE, RD = "#0B1638", "#4C5878", "#2347F0", "#DCE6FF", "#E4472E", "#FFD23F", "#CF2A24"
LATEST = load("px/latest.json")["q"]


def px(f):
    """Daily prices for one symbol, with the newest days added."""
    x = load(f"px/{f}.json"); d = [x["d0"]]
    for i in x["d"]: d.append(d[-1] + i)
    p = list(x["p"])
    for a, v in LATEST.get(f, {}).get("r", []):
        if a > d[-1]: d.append(a); p.append(v)
    return d, p



def P(pts):return 'M'+'L'.join(f'{x:.1f} {y:.1f}' for x,y in pts)

def T(x,y,s,a='start',c='currentColor',w=400,z=13):return f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{a}" fill="{c}" font-size="{z}" font-weight="{w}">{s}</text>'

def svg(w,h,b,l):return f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{l}" style="width:100%;height:auto;font-family:inherit">{b}</svg>'

def L(x1,y1,x2,y2,c='var(--g,#E3EAF6)',w=1,d=''):return f'<path d="M{x1:.1f} {y1:.1f}L{x2:.1f} {y2:.1f}" stroke="{c}" stroke-width="{w}" fill="none" {f"stroke-dasharray={chr(34)}{d}{chr(34)}" if d else ""}></path>'

def shell():
    X=lambda o:12+(o-50)/50*458;Y=lambda v:215-(v-10)/50*190;V=lambda o:30.77+(o-70)*.916;b=''
    for v in(10,20,30,40,50,60):b+=L(12,Y(v),470,Y(v))+T(478,Y(v)+4,f'${v}')
    for o in(50,60,70,80,90,100):b+=T(X(o),238,f'${o}','middle' if o>50 else 'start')
    b+=f'<path d="M{X(50):.1f} {Y(V(50)):.1f}L{X(87.5):.1f} {Y(46.81):.1f}L{X(50)} {Y(46.81):.1f}Z" fill="#fff" opacity=".16"></path>'
    b+=L(12,Y(46.81),470,Y(46.81),YE,2.5,'5 5')+T(18,Y(46.81)-9,'Share price, $46.81',c=YE,w=600)
    b+=f'<path d="{P([(X(o),Y(V(o))) for o in(50,100)])}" stroke="#fff" stroke-width="3.500" fill="none" stroke-linecap="round"></path>'
    b+=L(X(87.5),Y(46.81),X(87.5),215,'#fff',1.5,'3 4')+f'<circle cx="{X(87.5):.1f}" cy="{Y(46.81):.1f}" r="7" fill="{YE}" stroke="{INK}" stroke-width="3"></circle><circle cx="{X(70):.1f}" cy="{Y(30.77):.1f}" r="6" fill="#fff"></circle>'
    b+=T(X(70)+10,Y(30.77)+18,'$31 a share at $70 oil',c='#fff',w=600)+T(X(87.5)-8,207,'about $87','end','#fff',600)
    return svg(520,262,b+T(12,258,'Oil price a barrel'),'Shell value per share rises with the oil price and meets the share price at about $87 a barrel')

def heat():
    R=[('7.0x',[23.8,27.7,31.2,34.3,37.2]),('7.5x',[19.9,23.7,27.1,30.1,32.9]),('8.0x',[16.7,20.3,23.6,26.5,29.2]),('8.5x',[13.9,17.4,20.6,23.5,26.1]),('9.0x',[11.4,14.9,18.0,20.9,23.4]),('9.5x',[9.3,12.7,15.8,18.5,21.1]),('10x',[7.3,10.7,13.7,16.4,18.9])];b=''
    for i,c in enumerate(('7x','8x','9x','10x','11x')):b+=T(94+i*88,16,c,'middle')
    for j,(r,v) in enumerate(R):
        b+=T(38,46+j*32,r,'end')
        for i,x in enumerate(v):
            ok=x>=20;q=min(1,abs(x-20)/15);a=.18+.82*q
            mix=lambda c1,c2:'#'+''.join(f'{round(int(c1[k:k+2],16)*(1-q)+int(c2[k:k+2],16)*q):02x}' for k in(1,3,5))
            f=mix('#FFF3C4','#FFC61A') if ok else mix('#4E9787','#1C7564');tc=INK if ok else '#fff'
            b+=f'<rect x="{53+i*88}" y="{27+j*32}" width="82" height="27" rx="13.500" fill="{f}" {f"stroke={chr(34)}#fff{chr(34)} stroke-width={chr(34)}2.500{chr(34)}" if (i,j)==(2,4) else ""}></rect>'+T(94+i*88,45+j*32,f'{x:.1f}%','middle',tc,600)
    return svg(500,262,b,'Yearly return at each entry and exit multiple. The base case, 9x in and 9x out, returns 18.0%')

def risk():
    D=[('Copula model',5.66,5.64,1),('Rolling one year',5.53,5.13,0),('60/40',10.71,8.67,0),('S&amp;P 500',18.84,11.20,0)];X=lambda v:10+v/20*446;Y=lambda r:215-r/12*190;b=''
    for r in(0,3,6,9,12):b+=L(10,Y(r),456,Y(r))+T(464,Y(r)+4,f'{r}%')
    for v in(0,5,10,15,20):b+=T(X(v),236,f'{v}%','middle' if v else 'start')
    dd={'Copula model':'18%','60/40':'31%','S&amp;P 500':'55%'}
    for n,v,r,m in D:
        if n not in dd:continue
        R=float(dd[n][:-1])*.55;b+=f'<circle cx="{X(v):.1f}" cy="{Y(r):.1f}" r="{R:.1f}" fill="{RD if m else INK}" opacity="{1 if m else .22}"></circle>'
    b+=T(X(5.66),Y(5.64)+30,'Copula model','middle',INK,600)+T(X(5.66),Y(5.64)+46,'worst fall 18%','middle')+T(X(10.71),Y(8.67)+38,'60/40','middle',INK,600)+T(X(10.71),Y(8.67)+54,'worst fall 31%','middle')+T(X(18.84)-36,Y(11.2)+4,'S&amp;P 500','end',INK,600)+T(X(18.84)-36,Y(11.2)+20,'worst fall 55%','end')
    return svg(500,262,b+T(10,258,'Risk across, yearly return up. Bigger circles fell further.'),'Risk and return of the copula model, a 60/40 portfolio and the S&P 500')

def v5c():
    j=load('quant/backtest.json');k=[i for i,d in enumerate(j['dates']) if d>='2008-01-01'][::9];ds=[j['dates'][i] for i in k];b=''
    key=[x for x in j['nav'] if 'sp' in x.lower()][0];n=len(k);X=lambda i:10+i/(n-1)*440
    A=[j['nav']['v5c'][i]/j['nav']['v5c'][k[0]] for i in k];B=[j['nav'][key][i]/j['nav'][key][k[0]] for i in k];hi=math.log(max(max(A),max(B))*1.12);lo=math.log(min(B)*.95);Y=lambda v:158-(math.log(v)-lo)/(hi-lo)*150
    for v in(1,2,5,10,20):
        if lo<=math.log(v)<=hi:b+=L(10,Y(v),450,Y(v))+T(458,Y(v)+4,f'{v}x')
    b+=f'<path d="{P([(X(i),Y(v)) for i,v in enumerate(A)])}L{X(n-1)} 158L10 158Z" fill="#fff" opacity=".12"></path><path d="{P([(X(i),Y(v)) for i,v in enumerate(B)])}" fill="none" stroke="{YE}" stroke-width="1.800"></path><path d="{P([(X(i),Y(v)) for i,v in enumerate(A)])}" fill="none" stroke="#fff" stroke-width="2.200"></path>'
    D1=[j['drawdown']['v5c'][i] for i in k];D2=[j['drawdown'][key][i] for i in k];Z=lambda v:176-v*95
    b+=f'<path d="M10 176L{P([(X(i),Z(v)) for i,v in enumerate(D2)])[1:]}L450 176Z" fill="{YE}" opacity=".45"></path><path d="M10 176L{P([(X(i),Z(v)) for i,v in enumerate(D1)])[1:]}L450 176Z" fill="#fff" opacity=".6"></path>'
    b+=T(458,180,'0%')+T(458,227,'−50%')
    for y in(2008,2014,2020,2026):
        i=min(range(n),key=lambda q:abs(int(ds[q][:4])-y)+(ds[q][5:7]!='01')*.1);b+=T(X(i),250,str(y),'middle' if y!=2008 else 'start')
    b+=T(20,22,'v5c',c='#fff',w=600)+T(68,22,'S&amp;P 500 in pounds',c=YE,w=600)
    return svg(500,262,b,'Growth of v5c and the S&P 500 since 2008, with the size of each fall below')

def candles():
    d,p=px('NVDA');wk={}
    for a,b_ in zip(d,p):wk.setdefault((a+3)//7,[]).append(b_)
    ks=sorted(wk);ks=[k for k in ks if DT.date(2022,8,15)<=E0+DT.timedelta(k*7-3)<=DT.date(2023,9,4)];C=[];pv=None
    for k in sorted(wk):
        v=wk[k];o=pv if pv else v[0]
        if k in ks:C.append((k*7-3,o,max(v+[o]),min(v+[o]),v[-1]))
        pv=v[-1]
    hi=max(c[2] for c in C)*1.03;lo=min(c[3] for c in C)*.9;n=len(C);X=lambda i:14+(i+.5)/n*640;Y=lambda v:300-(v-lo)/(hi-lo)*250;b=''
    for v in(10,20,30,40,50):
        if lo<v<hi:b+=L(14,Y(v),654,Y(v))+T(664,Y(v)+5,f'${v}',z=16)
    for i,(t,o,h,l,c) in enumerate(C):
        f=YE if c>=o else '#FF7F66';b+=L(X(i),Y(h),X(i),Y(l),f,1.4)+f'<rect x="{X(i)-3.6:.1f}" y="{Y(max(o,c)):.1f}" width="7.200" height="{max(2,abs(Y(o)-Y(c))):.1f}" rx="2" fill="{f}"></rect>'
        dt=E0+DT.timedelta(t)
        if dt.day<=7 and dt.month%3==1:b+=T(X(i),330,dt.strftime('%b %Y'),'middle',z=16)
    for day,tx,up in((19235,'US limits chip sales to China',70),(19326,'ChatGPT is released',104),(19501,'Forecast 50% above expectations',22)):
        i=min(range(n),key=lambda q:abs(C[q][0]-day));y=Y(C[i][2]);ty=up;w=len(tx)*7.9+28;an=max(14,min(X(i)-w/2,640-w))
        b+=L(X(i),ty+15,X(i),y-5,'#fff',1.3,'2 4')+f'<rect x="{an:.1f}" y="{ty-13}" width="{w:.0f}" height="28" rx="14" fill="#fff"></rect>'+T(an+w/2,ty+6,tx,'middle',INK,600,15)
    return svg(710,336,b,'Weekly Nvidia prices from August 2022 to September 2023 with three news events marked')

def fed():
    m=load('market-game.json')['macro'];d0=17536;X=lambda w:10+w/469*430;Y=lambda r:190-r/6*160;b='';Q={'A':'#CFE0FF','B':'#FFE0B8','C':'#CDEFE2','D':'#FFD3C6'}
    seg=[];
    for i,r in enumerate(m):
        e=m[i+1][0] if i+1<len(m) else 469
        if seg and seg[-1][2]==r[6]:seg[-1][1]=e
        else:seg.append([r[0],e,r[6]])
    for a,e,q in seg:b+=f'<rect x="{X(a):.1f}" y="14" width="{X(e)-X(a)+.4:.1f}" height="176" fill="{Q[q]}" opacity=".75"></rect>'
    for r in(0,2,4,6):b+=L(10,Y(r),440,Y(r),'#fff',1)+T(456,Y(r)+5,f'{r}%',z=16)
    pts=[]
    for i,r in enumerate(m):
        e=m[i+1][0] if i+1<len(m) else 469;pts+=[(X(r[0]),Y(r[1])),(X(e),Y(r[1]))]
    b+=f'<path d="{P(pts)}" fill="none" stroke="{INK}" stroke-width="2.800" stroke-linejoin="round"></path><circle cx="440" cy="{Y(m[-1][1]):.1f}" r="6" fill="{INK}" stroke="#fff" stroke-width="2.500"></circle>'
    for y in(2018,2020,2022,2024,2026):b+=T(X((dn(f'{y}-01-02')-d0)/7),213,str(y),'start' if y==2018 else 'middle',z=16)
    return svg(490,220,b,'The US interest rate since 2018, coloured by whether rates and the Fed balance sheet were rising or falling'),Q

def track():
    d,p=px('VWRP.L');d0=dn('2021-01-01');u=0;paid=0;out=[];seen=set()
    for a,q in zip(d,p):
        if a<d0:continue
        k=(E0+DT.timedelta(a)).strftime('%Y%m')
        if k not in seen:seen.add(k);u+=200/q;paid+=200
        out.append((a,u*q,paid))
    o=out[::8]+[out[-1]];hi=o[-1][1]*1.08;t0,t1=o[0][0],o[-1][0];X=lambda t:10+(t-t0)/(t1-t0)*600;Y=lambda v:200-v/hi*180;b=''
    st=5000
    for v in range(0,int(hi),st):b+=L(10,Y(v),610,Y(v))+T(620,Y(v)+5,f'£{v//1000}k' if v else '£0',z=15)
    b+=f'<path d="{P([(X(a),Y(v)) for a,v,_ in o])}L610 200L10 200Z" fill="{BL}" opacity=".12"></path><path d="{P([(X(a),Y(c)) for a,_,c in o])}" fill="none" stroke="{MU}" stroke-width="2" stroke-dasharray="4 5"></path><path d="{P([(X(a),Y(v)) for a,v,_ in o])}" fill="none" stroke="{BL}" stroke-width="2.800"></path>'
    for y in range(2021,2027):b+=T(X(max(t0,dn(f'{y}-01-01'))),224,str(y),'start' if y==2021 else 'middle',z=15)
    b+=T(X(t0+(t1-t0)*.62)-8,Y(9800)-22,'Value','end',BL,600,15)+T(X(t0+(t1-t0)*.8)+8,Y(11200)+20,'Paid in','start',MU,600,15)
    return svg(664,232,b,'Example of £200 a month paid into a world index fund since 2021'),o[-1]


def at(d, p, x): return p[max(0, bisect.bisect_right(d, x) - 1)]


def holdings():
    rows = {r["ticker"]: r for r in load("track-record.json")["rows"]}; sd, sp = px("SPY"); fd, fp = px("GBPUSD"); out = []
    for c in load("track-record-calls.json")["calls"]:
        r = rows.get(c["ticker"])
        if c["kind"] != "call" or not c.get("show") or not r or r.get("ret") is None: continue
        d, p = px(c["yahoo"]); end = dn(r["priceDate"])
        if end > d[-1]: d.append(end); p.append(r["price"])
        k = [i for i, x in enumerate(d) if end - 1095 <= x <= end]; d = [d[i] for i in k]; p = [p[i] for i in k]; p[-1] = r["price"]
        s = [at(sd, sp, x) / (at(fd, fp, x) if r["currency"] == "GBP" else 1) for x in d]; base = s[-1] / (1 + r["spyRet"])
        out.append({"t": c["ticker"], "n": r["short"], "w": c["thesis"], "u": r["url"], "c": {"USD": "$", "GBP": "£"}[r["currency"]], "pr": r["entryPrice"], "ret": round(r["ret"] * 100, 1),
                    "lots": [dn(l[0]) for l in c["lots"]], "d0": d[0], "d": [b - a for a, b in zip(d, d[1:])], "p": [round(x / r["entryPrice"] * 100 - 100, 2) for x in p], "s": [round(x / base * 100 - 100, 1) for x in s]})
    return sorted(out, key=lambda h: -h["ret"])


def field():
    """Yearly profit growth each company needs for an 8% return, the same sum as what-the-price-assumes.html."""
    U = {x["s"]: x["n"] for x in load("px/universe.json")}; fx = {"GBP": 1, "USD": LATEST["GBPUSD"]["r"][-1][1], "EUR": LATEST["GBPEUR"]["r"][-1][1]}; out = []
    for r in load("profits.json")["rows"]:
        if r["s"] not in LATEST or r["s"] not in U or r["c"] not in fx or r["t"] <= 0: continue
        q = LATEST[r["s"]]; day, v = q["r"][-1]; pe = v / fx[q["c"]] * fx[r["c"]] * r["sh"] / r["t"]
        try: y = sum(a for d, a in load(f"px/{r['s']}.json").get("dv", []) if d > day - 365) / v
        except FileNotFoundError: y = 0
        a, b = r["y"][0], r["y"][-1]
        out.append([r["s"], re.sub(r"^British Airways owner | \(A\)$", "", U[r["s"]]), round(((1.08 - y) * (pe / 17) ** .2 - 1) * 100, 1), round(((b / a) ** (1 / 3) - 1) * 100, 1) if a > 0 and b > 0 else None])
    return sorted(out, key=lambda x: x[1].lower())


def day(d): return f"{d.day} {d:%B}"


def data():
    q = load("fed-monitor.json")["quadrant"]; mv = q["lastMove"]; f, _ = fed(); t, tv = track(); M = load("macro.json")["markets"]
    return {"at": load("track-record.json")["asOf"], "h": holdings(), "f": field(), "fed": f, "track": t, "v5c": v5c(),
            "fedt": f'The US interest rate is {q["fedFunds"][1]:g}%, after a {"rise" if mv["dir"] == "hike" else "cut"} on {day(DT.date.fromisoformat(mv["date"]))}.'.replace(".5%", ".50%"),
            "trackt": f"The £{tv[2]:,.0f} paid in is now worth £{round(tv[1], -2):,.0f} before fees.",
            "q": [[n, M[k]["value"], M[k]["change_pct"]] for n, k in (("S&P 500", "sp500"), ("FTSE 100", "ftse100"), ("Pound in dollars", "gbpusd"), ("Brent oil", "brent"), ("Gold", "gold")) if k in M]}


def main():
    H = data(); (ROOT / "data/home.json").write_text(json.dumps(H, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("home data:", [(h["t"], h["ret"], h["p"][-1], h["s"][-1]) for h in H["h"]], len(H["f"]), "companies;", H["fedt"], H["trackt"])
    if "data" in sys.argv[1:]: return
    t = (ROOT / "scripts/home_layout.html").read_text(encoding="utf-8"); n = (ROOT / "newsletter.html").read_text(encoding="utf-8")
    iss = re.search(r'<a class="iss" href="([^"]+)"><span>Latest issue, ([^<]+)</span><b>(.*?)</b>', n)
    V = {"shell": shell(), "heat": heat(), "risk": risk(), "v5c": H["v5c"], "candles": candles(), "fed": H["fed"], "track": H["track"], "fedt": H["fedt"], "trackt": H["trackt"], "issue_url": iss[1], "issue": iss[3],
         "tabs": "".join(f'<li><a href="{h["u"]}">{h["n"]} {"+" if h["ret"] >= 0 else "−"}{abs(h["ret"])}%</a></li>' for h in H["h"])}
    for k, v in V.items(): t = t.replace("{{" + k + "}}", v)
    assert "{{" not in t, re.findall(r"\{\{.*?\}\}", t)
    (ROOT / "index.html").write_text(t, encoding="utf-8")
    import build_commentary; build_commentary.main()


if __name__ == "__main__":
    main()
