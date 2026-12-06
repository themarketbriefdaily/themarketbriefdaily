import sys;sys.path.insert(0,'/tmp')
from pagekit import page
S='''<style>
.cg{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.25fr);gap:32px;align-items:start;margin-top:22px}
@media(max-width:860px){.cg{grid-template-columns:1fr}}
.cf{border-top:2px solid var(--ink);padding-top:6px}.cf label{display:block;padding:11px 0;border-bottom:1px solid var(--hair);font-size:14px;color:var(--ink2)}
.cf label span{display:block;margin-bottom:5px}.cf input,.cf select{width:100%;padding:10px 11px;border:1px solid #9aa8a3;border-radius:0;font:inherit;font-size:16px;background:#fff;color:var(--ink)}
.cf input:focus-visible,.cf select:focus-visible,.cf button:focus-visible{outline:2px solid var(--brass);outline-offset:1px}
.cf .h{font-size:12px;color:#5b6b66;margin-top:4px}
.kp{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:1px;background:var(--hair);border:1px solid var(--hair);margin-bottom:24px}
.kp div{background:#fff;padding:14px 16px}.kp small{display:block;font-size:12px;color:var(--ink2)}.kp b{display:block;font-family:Newsreader,Georgia,serif;font-size:26px;color:var(--ink);margin-top:2px}
.kp .main{background:var(--ink)}.kp .main small{color:#bcd0c8}.kp .main b{color:#fff}
.up{color:#118A5E}.dn{color:#a3382c}
.nt{font-size:13px;color:var(--ink2);max-width:70ch;margin-top:14px}.err{color:#a3382c;font-size:14px;min-height:20px}
.tbl{width:100%;border-collapse:collapse;font-size:13.5px;font-variant-numeric:tabular-nums}.tbl th,.tbl td{padding:8px 10px;border-bottom:1px solid var(--hair);text-align:right;white-space:nowrap}.tbl th:first-child,.tbl td:first-child{text-align:left}.tbl thead th{border-bottom:2px solid var(--ink)}
.tbl td.cur{outline:2px solid var(--brass);outline-offset:-2px;font-weight:600}
.chart{margin:8px 0 24px}.cap{font-size:13px;color:var(--ink2);margin:0 0 8px}
</style>'''
# ---------- DCF
dcf_body=S+'''<div class="blk" id="calc"><h2>Calculator</h2><p class="lead">Project free cash flow for up to ten years, add a terminal value, and discount at the WACC. Figures are in millions of the currency you use; defaults are illustrative, not a real company.</p>
<div class="cg"><form class="cf" id="f" onsubmit="return false" aria-label="DCF assumptions">
<label><span>Starting revenue (m)</span><input id="rev" type="number" step="any" value="1000"></label>
<label><span>Revenue growth per year (%)</span><input id="gr" type="number" step="any" value="8"></label>
<label><span>EBIT margin (%)</span><input id="mg" type="number" step="any" value="18"></label>
<label><span>Tax rate (%)</span><input id="tx" type="number" step="any" value="25"></label>
<label><span>Net reinvestment (% of revenue)</span><input id="cx" type="number" step="any" value="5"><div class="h">Capex plus working-capital investment, minus depreciation</div></label>
<label><span>WACC (%)</span><input id="wc" type="number" step="any" value="8.5"></label>
<label><span>Terminal growth (%)</span><input id="tg" type="number" step="any" value="2.5"></label>
<label><span>Forecast years</span><input id="yr" type="number" min="1" max="10" step="1" value="10"></label>
<label><span>Net debt (m)</span><input id="nd" type="number" step="any" value="400"></label>
<label><span>Shares outstanding (m)</span><input id="sh" type="number" step="any" value="100"></label>
<label><span>Current share price (optional)</span><input id="px" type="number" step="any" value="" placeholder="e.g. 18.50"></label>
</form>
<div aria-live="polite"><p class="err" id="er"></p><div class="kp" id="kp"></div>
<p class="cap">Present value of each year's free cash flow and of the terminal value (m)</p><div class="chart" id="ch"></div></div></div>
<h2 style="margin-top:40px" id="sens-h">Sensitivity</h2><p class="lead">Value per share as WACC and terminal growth change. The outlined cell is your base case.</p><div class="scroll" id="sens"></div>
<h2 style="margin-top:40px">Projection</h2><div class="scroll" id="proj"></div>
<p class="nt">Method: free cash flow = revenue &times; EBIT margin &times; (1 &minus; tax) &minus; net reinvestment. Terminal value = FCF in the final year &times; (1 + g) / (WACC &minus; g), discounted with the final year. Cash flows arrive at year end. Equity value = enterprise value &minus; net debt. A calculator shows what your assumptions imply; it does not test whether they are right. Terminal value is usually most of the answer, so read the sensitivity table before the headline number.</p></div>'''
dcf_js='''(function(){var $=function(i){return document.getElementById(i)};
function run(w,g,p){var r=p.rev,F=[],pv=[],tot=0;for(var t=1;t<=p.yr;t++){r*=1+p.gr;var f=r*p.mg*(1-p.tx)-r*p.cx;F.push({t:t,r:r,e:r*p.mg,n:r*p.mg*(1-p.tx),c:r*p.cx,f:f,d:f/Math.pow(1+w,t)});tot+=F[t-1].d}
var tv=F[p.yr-1].f*(1+g)/(w-g),pvt=tv/Math.pow(1+w,p.yr),ev=tot+pvt;return{F:F,tv:tv,pvt:pvt,sum:tot,ev:ev,eq:ev-p.nd,ps:(ev-p.nd)/p.sh}}
function fm(x,d){return x.toLocaleString('en-GB',{minimumFractionDigits:d||0,maximumFractionDigits:d||0})}
function go(){var p={rev:+$('rev').value,gr:$('gr').value/100,mg:$('mg').value/100,tx:$('tx').value/100,cx:$('cx').value/100,wc:$('wc').value/100,tg:$('tg').value/100,yr:Math.round(+$('yr').value),nd:+$('nd').value,sh:+$('sh').value,px:$('px').value===''?null:+$('px').value};
var bad='';if(!(p.yr>=1&&p.yr<=10))bad='Forecast years must be between 1 and 10.';else if(!(p.sh>0))bad='Shares outstanding must be above zero.';else if(!(p.wc>p.tg))bad='WACC must be higher than terminal growth, or the terminal value is undefined.';
$('er').textContent=bad;if(bad){return}
var b=run(p.wc,p.tg,p),k='<div class="main"><small>Value per share</small><b>'+fm(b.ps,2)+'</b></div><div><small>Enterprise value (m)</small><b>'+fm(b.ev)+'</b></div><div><small>Equity value (m)</small><b>'+fm(b.eq)+'</b></div><div><small>Terminal value share of EV</small><b>'+fm(100*b.pvt/b.ev)+'%</b></div>';
if(p.px){var u=b.ps/p.px-1;k+='<div><small>Versus current price</small><b class="'+(u>=0?'up':'dn')+'">'+(u>=0?'+':'')+fm(100*u,1)+'%</b></div>'}$('kp').innerHTML=k;
var lab=b.F.map(function(x){return 'Y'+x.t}).concat(['Terminal']),val=b.F.map(function(x){return x.d}).concat([b.pvt]);
MBD.bar($('ch'),{labels:lab,series:[{name:'Present value',color:'#118A5E',colors:val.map(function(_,i){return i==val.length-1?'#C28A2C':'#118A5E'}),values:val}],fmt:function(v){return fm(v)},valueLabels:b.F.length<=6});
var ws=[-2,-1,0,1,2].map(function(i){return p.wc+i*0.01}),gs=[-1,-.5,0,.5,1].map(function(i){return p.tg+i*0.01}),h='<table class="tbl"><thead><tr><th>WACC \\\\ g</th>'+gs.map(function(g){return '<th>'+fm(g*100,1)+'%</th>'}).join('')+'</tr></thead><tbody>';
ws.forEach(function(w,i){h+='<tr><td>'+fm(w*100,1)+'%</td>';gs.forEach(function(g,j){h+=(w>g)?'<td class="'+(i==2&&j==2?'cur':'')+'">'+fm(run(w,g,p).ps,2)+'</td>':'<td>n/a</td>'});h+='</tr>'});$('sens').innerHTML=h+'</tbody></table>';
var q='<table class="tbl"><thead><tr><th>Year</th><th>Revenue</th><th>EBIT</th><th>NOPAT</th><th>Reinvestment</th><th>FCF</th><th>PV of FCF</th></tr></thead><tbody>';b.F.forEach(function(x){q+='<tr><td>'+x.t+'</td><td>'+fm(x.r)+'</td><td>'+fm(x.e)+'</td><td>'+fm(x.n)+'</td><td>'+fm(x.c)+'</td><td>'+fm(x.f)+'</td><td>'+fm(x.d)+'</td></tr>'});
q+='<tr><td>Terminal</td><td></td><td></td><td></td><td></td><td>'+fm(b.tv)+'</td><td>'+fm(b.pvt)+'</td></tr></tbody></table>';$('proj').innerHTML=q}
document.getElementById('f').addEventListener('input',go);window.addEventListener('load',go)})();'''
page("tools/dcf.html","DCF valuation calculator","Free discounted cash flow calculator with a WACC and terminal growth sensitivity table. No sign-up.",
 '<a href="/">Home</a> / <a href="/tools/">Tools</a> / DCF',"DCF valuation calculator","Turn growth, margin and discount-rate assumptions into a value per share, and see how much of it rests on the terminal value.",
 "library-research.jpg","A research library",[("calc","Calculator"),("sens-h","Sensitivity")],dcf_body,"Want the theory?","The Equity Analysis course derives the model and its limits.","DCF%20calculator",js=dcf_js,nav="Education")
# ---------- Bond
bond_body=S+'''<div class="blk" id="calc"><h2>Calculator</h2><p class="lead">Enter a bond's price and terms to get its yield to maturity, duration and convexity, and see how its price responds to yields.</p>
<div class="cg"><form class="cf" id="f" onsubmit="return false" aria-label="Bond inputs">
<label><span>Face value</span><input id="fv" type="number" step="any" value="100"></label>
<label><span>Annual coupon rate (%)</span><input id="cp" type="number" step="any" value="4.5"></label>
<label><span>Market price (clean)</span><input id="pr" type="number" step="any" value="96.5"></label>
<label><span>Years to maturity</span><input id="yrs" type="number" step="any" value="10"></label>
<label><span>Coupons per year</span><select id="fq"><option value="1">Annual</option><option value="2" selected>Semi-annual</option><option value="4">Quarterly</option></select></label>
<label><span>Expected inflation (%)</span><input id="inf" type="number" step="any" value="2.5"></label>
</form>
<div aria-live="polite"><p class="err" id="er"></p><div class="kp" id="kp"></div><p class="cap">Price against yield: the curve is convex, so a fall in yields adds more than an equal rise subtracts</p><div class="chart" id="ch"></div></div></div>
<p class="nt">Method: yield to maturity solves for the annual rate that makes the discounted coupons and face value equal the price, found by bisection. Cash flows are discounted per coupon period with whole periods to maturity, so the price is clean and accrued interest is ignored. Macaulay duration is the present-value-weighted average time of the cash flows; modified duration divides it by (1 + y/m). Real yield uses the Fisher relation (1 + y)/(1 + inflation) &minus; 1. The price change shown is the exact repricing, not the duration estimate.</p></div>'''
bond_js='''(function(){var $=function(i){return document.getElementById(i)};
function fm(x,d){return x.toLocaleString('en-GB',{minimumFractionDigits:d,maximumFractionDigits:d})}
function pv(y,c,n,m,F){var s=0,r=y/m;for(var k=1;k<=n;k++)s+=c/Math.pow(1+r,k);return s+F/Math.pow(1+r,n)}
function go(){var F=+$('fv').value,c=$('cp').value/100,P=+$('pr').value,T=+$('yrs').value,m=+$('fq').value,inf=$('inf').value/100,n=Math.round(T*m),cf=F*c/m,bad='';
if(!(F>0&&P>0&&n>=1))bad='Face value, price and years to maturity must be positive (at least one coupon period).';$('er').textContent=bad;if(bad)return;
var lo=-0.5*m+0.0001,hi=2,y;for(var i=0;i<200;i++){y=(lo+hi)/2;if(pv(y,cf,n,m,F)>P)lo=y;else hi=y}
var r=y/m,mac=0,cx=0,pvt=0;for(var k=1;k<=n;k++){var f=cf+(k==n?F:0),d=f/Math.pow(1+r,k);pvt+=d;mac+=k*d;cx+=k*(k+1)*d/Math.pow(1+r,2)}
mac=mac/pvt/m;var mod=mac/(1+r);cx=cx/pvt/(m*m);var cy=F*c/P,real=(1+y)/(1+inf)-1,up=pv(y+.01,cf,n,m,F)/P-1,dn=pv(y-.01,cf,n,m,F)/P-1;
$('kp').innerHTML='<div class="main"><small>Yield to maturity</small><b>'+fm(y*100,2)+'%</b></div><div><small>Current yield</small><b>'+fm(cy*100,2)+'%</b></div><div><small>Real yield (Fisher)</small><b>'+fm(real*100,2)+'%</b></div><div><small>Macaulay duration (years)</small><b>'+fm(mac,2)+'</b></div><div><small>Modified duration</small><b>'+fm(mod,2)+'</b></div><div><small>Convexity</small><b>'+fm(cx,1)+'</b></div><div><small>Price if yield +1pp</small><b class="dn">'+fm(up*100,1)+'%</b></div><div><small>Price if yield &minus;1pp</small><b class="up">+'+fm(dn*100,1)+'%</b></div>';
var xs=[],ys=[];for(var j=-3;j<=3;j+=1){var yy=y+j/100;if(yy>-0.4){xs.push(yy);ys.push(pv(yy,cf,n,m,F))}}
MBD.line($('ch'),{x:xs,series:[{name:'Bond price',color:'#118A5E',values:ys}],fmt:function(v){return fm(v,1)},xfmt:function(v){return fm(v*100,1)+'%'},xlabel:'Yield to maturity',free:true,every:2,ref:[{x:y,label:'Your yield'}]})}
document.getElementById('f').addEventListener('input',go);window.addEventListener('load',go)})();'''
page("tools/bond-yield.html","Bond yield calculator","Free bond calculator: yield to maturity, duration, convexity, real yield and price sensitivity.",
 '<a href="/">Home</a> / <a href="/tools/">Tools</a> / Bond yield',"Bond yield calculator","Yield to maturity, duration and convexity from a price and a coupon, with the price-yield curve.",
 "library-research.jpg","A research library",[("calc","Calculator")],bond_body,"Want the theory?","The Derivatives Pricing and Risk Management courses cover duration and convexity.","Bond%20calculator",js=bond_js,nav="Education")
# ---------- index
def row(h,ty,t,p,c): return f'<a href="{h}"><span class="ty" style="--c:{c}"><i></i>{ty}</span><div><h3>{t}</h3><p>{p}</p></div><span class="fig"></span><time></time></a>'
idx='<div class="blk" id="tools"><h2>Calculators</h2><p class="lead">Free, no sign-up. Each page states its method under the result.</p><div class="idx">'+row("/tools/dcf.html","Valuation","DCF valuation calculator","Value per share from growth, margin and WACC, with a sensitivity table.","#C28A2C")+row("/tools/bond-yield.html","Fixed income","Bond yield calculator","Yield to maturity, duration, convexity and the price-yield curve.","#C28A2C")+'</div></div><div class="blk" id="more"><h2>Related</h2><div class="idx">'+row("/glossary.html","Reference","Glossary","237 terms with formulas and links to the lessons.","#6F8FA6")+row("/education.html","Courses","Education","Six courses with worked examples and quizzes.","#118A5E")+'</div></div>'
page("tools/index.html","Tools","Free finance calculators from The Market Brief Daily: DCF valuation and bond yield.",
 '<a href="/">Home</a> / Tools',"Tools","Calculators that show their method, so you can see what an answer depends on.",
 "library-research.jpg","A research library",[("tools","Calculators"),("more","Related")],idx,"Suggest a tool","Tell me what calculator would be useful.","Tool%20request",nav="Education")
open('/tmp/build/tools/macro-dashboard.html','w').write('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Tools | The Market Brief Daily</title><meta name="robots" content="noindex"><meta http-equiv="refresh" content="0;url=/tools/"><meta name="viewport" content="width=device-width, initial-scale=1"><script>location.replace("/tools/");</script></head><body style="font:16px/1.6 system-ui,sans-serif;padding:48px"><p>This page has moved. <a href="/tools/">Continue to the tools page</a>.</p></body></html>')
print('ok')
