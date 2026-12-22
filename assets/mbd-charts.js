/* The Market Brief Daily: small shared SVG charts with hover tooltips. No dependencies. */
(function(){
const NS='http://www.w3.org/2000/svg';
const el=(t,a)=>{const e=document.createElementNS(NS,t);for(const k in a)e.setAttribute(k,a[k]);return e};
const txt=(x,y,s,o={})=>{const t=el('text',Object.assign({x,y,class:'ax'},o));t.textContent=s;return t};
function tip(box){let t=box.querySelector('.tip');if(!t){t=document.createElement('div');t.className='tip';t.setAttribute('role','status');box.appendChild(t)}return t}
function fill(t,title,rows){t.textContent='';const d=document.createElement('div');d.className='d';d.textContent=title;t.appendChild(d);
 rows.forEach(([nm,c,v])=>{const r=document.createElement('div');r.className='r';r.style.setProperty('--c',c);const i=document.createElement('i'),b=document.createElement('b'),s=document.createElement('span');b.textContent=v;s.textContent=nm;r.append(i,b,s);t.appendChild(r)})}
function place(t,x,W){const tw=t.offsetWidth;let lx=x+14;if(lx+tw>W)lx=x-tw-14;t.style.left=Math.max(0,lx)+'px'}
function niceTicks(lo,hi,n){const span=hi-lo||1,step0=span/n,mag=Math.pow(10,Math.floor(Math.log10(step0))),f=step0/mag,step=(f<1.5?1:f<3?2:f<7?5:10)*mag;const a=[];for(let v=Math.ceil(lo/step)*step;v<=hi+1e-9;v+=step)a.push(+v.toFixed(10));return a}
function legend(box,series){if(series.length<2||box.querySelector('.clg'))return;const l=document.createElement('div');l.className='clg';series.forEach(s=>{const sp=document.createElement('span');sp.style.setProperty('--c',s.color);sp.textContent=s.name;l.appendChild(sp)});const a=box.querySelector('.csub')||box.querySelector('h3');a?a.after(l):box.insertBefore(l,box.firstChild)}
/* grouped or single bars. opts: labels, series[{name,color,values,colors?}], fmt, height, highlight, ref:[{v,label}], tipTitle */
function bar(box,o){legend(box,o.series);let svg=box.querySelector('svg');if(!svg){svg=el('svg',{});box.appendChild(svg)}const t=tip(box);
 const draw=()=>{const W=Math.max(260,box.clientWidth),sm=W<560,H=o.height||(sm?220:260),T=14,B=30,L=sm?40:48,R=8;svg.setAttribute('viewBox','0 0 '+W+' '+H);svg.setAttribute('height',H);svg.textContent='';
  const all=o.series.flatMap(s=>s.values).concat((o.ref||[]).map(r=>r.v)),lo=Math.min(0,...all),hi=Math.max(0,...all),pad=(hi-lo)*.08,y0=lo<0?lo-pad:0,y1=hi+pad,Y=v=>T+(y1-v)/(y1-y0)*(H-T-B);
  niceTicks(y0,y1,4).forEach(v=>{svg.appendChild(el('line',{x1:L,x2:W-R,y1:Y(v),y2:Y(v),stroke:v===0?'#9AA8A3':'#E6EAE8'}));svg.appendChild(txt(L-8,Y(v)+4,o.fmt(v),{'text-anchor':'end'}))});
  const n=o.labels.length,slot=(W-L-R)/n,k=o.series.length,bw=Math.max(4,Math.min(o.maxBar||44,(slot*.72)/k));
  o.labels.forEach((lab,i)=>{const cx=L+slot*i+slot/2;o.series.forEach((s,j)=>{const v=s.values[i];if(v==null)return;const x=cx-(bw*k+2*(k-1))/2+j*(bw+2),c=s.colors?s.colors[i]:s.color;
    const hl=o.highlight===i;svg.appendChild(el('rect',{x,y:Math.min(Y(v),Y(0)),width:bw,height:Math.max(1.5,Math.abs(Y(v)-Y(0))),fill:c,rx:3,'fill-opacity':o.highlight!=null&&!hl?.55:1}));
    if(o.valueLabels&&(!sm||k==1)){svg.appendChild(txt(x+bw/2,v>=0?Y(v)-6:Y(v)+14,o.fmt(v),{'text-anchor':'middle',style:'font-weight:600;fill:#0E2A23'}))}});
   const every=Math.ceil(n/Math.max(3,Math.floor((W-L)/58)));if(i%every===0)svg.appendChild(txt(cx,H-8,lab,{'text-anchor':'middle',style:o.highlight===i?'font-weight:700;fill:#0E2A23':''}));
   const hit=el('rect',{x:L+slot*i,y:0,width:slot,height:H,fill:'transparent'});hit.addEventListener('pointerenter',()=>{fill(t,(o.tipTitle?o.tipTitle(lab,i):lab),o.series.filter(s=>s.values[i]!=null).map(s=>[s.name,s.colors?s.colors[i]:s.color,o.fmt(s.values[i])+(s.note?s.note(i):'')]));t.style.opacity=1;place(t,cx,W)});hit.addEventListener('pointerleave',()=>t.style.opacity=0);svg.appendChild(hit)});
  (o.ref||[]).forEach(r=>{svg.appendChild(el('line',{x1:L,x2:W-R,y1:Y(r.v),y2:Y(r.v),stroke:'#0E2A23','stroke-dasharray':'4 4','stroke-opacity':.6}));{const lb=txt(L+6,Y(r.v)-6,r.label,{style:'fill:#0E2A23;paint-order:stroke;stroke:#fff;stroke-width:4px'});svg.appendChild(lb)}})};
 draw();let rt;addEventListener('resize',()=>{clearTimeout(rt);rt=setTimeout(draw,120)})}
/* lines on a numeric x. opts: x[], series[{name,color,values}], fmt, xfmt, height, ref, xlabel */
function line(box,o){legend(box,o.series);let svg=box.querySelector('svg');if(!svg){svg=el('svg',{});box.appendChild(svg)}const t=tip(box);
 const draw=()=>{const W=Math.max(260,box.clientWidth),sm=W<560,H=o.height||(sm?220:260),T=14,B=o.xlabel?46:30,L=sm?40:48,R=sm?90:120;svg.setAttribute('viewBox','0 0 '+W+' '+H);svg.setAttribute('height',H);svg.textContent='';
  const xs=o.x,xl=Math.min(...xs),xh=Math.max(...xs),X=v=>L+(v-xl)/(xh-xl)*(W-L-R),all=o.series.flatMap(s=>s.values).filter(v=>v!=null),lo=o.free?Math.min(...all):Math.min(0,...all),hi=o.free?Math.max(...all):Math.max(0,...all),pad=(hi-lo)*.1,y0=lo-pad,y1=hi+pad,Y=v=>T+(y1-v)/(y1-y0)*(H-T-B);
  niceTicks(y0,y1,4).forEach(v=>{svg.appendChild(el('line',{x1:L,x2:W-R,y1:Y(v),y2:Y(v),stroke:Math.abs(v)<1e-9?'#9AA8A3':'#E6EAE8'}));svg.appendChild(txt(L-8,Y(v)+4,o.fmt(v),{'text-anchor':'end'}))});
  xs.forEach((v,i)=>{if(!o.every||i%o.every==0)svg.appendChild(txt(X(v),H-(o.xlabel?24:8),o.xfmt(v),{'text-anchor':'middle'}))});if(o.xlabel)svg.appendChild(txt(L+(W-L-R)/2,H-4,o.xlabel,{'text-anchor':'middle'}));
  (o.ref||[]).forEach(r=>{svg.appendChild(el('line',{x1:X(r.x),x2:X(r.x),y1:T,y2:H-B,stroke:'#0E2A23','stroke-dasharray':'4 4','stroke-opacity':.5}));svg.appendChild(txt(X(r.x)+6,T+10,r.label,{style:'fill:#0E2A23'}))});
  const ends=[];o.series.forEach(s=>{const pts=xs.map((x,i)=>[x,s.values[i]]).filter(p=>p[1]!=null);svg.appendChild(el('path',{d:pts.map((p,i)=>(i?'L':'M')+X(p[0])+' '+Y(p[1])).join(''),fill:'none',stroke:s.color,'stroke-width':2.25}));
   if(o.dots!==false)pts.forEach(p=>svg.appendChild(el('circle',{cx:X(p[0]),cy:Y(p[1]),r:4,fill:s.color,stroke:'#fff','stroke-width':2})));const lp=pts[pts.length-1];ends.push([X(lp[0])+10,Y(lp[1])+4,s.name])});
  ends.sort((a,b)=>a[1]-b[1]).forEach((e,i)=>{if(i&&e[1]-ends[i-1][1]<15&&Math.abs(e[0]-ends[i-1][0])<60)e[1]=ends[i-1][1]+15;svg.appendChild(txt(e[0],e[1],e[2],{style:'font-weight:600;fill:#0E2A23'}))});
  xs.forEach((x,i)=>{const w=(W-L-R)/(xs.length-1||1),hit=el('rect',{x:X(x)-w/2,y:0,width:w,height:H,fill:'transparent'});hit.addEventListener('pointerenter',()=>{fill(t,o.xfmt(x)+(o.xunit||''),o.series.filter(s=>s.values[i]!=null).map(s=>[s.name,s.color,o.fmt(s.values[i])]));t.style.opacity=1;place(t,X(x),W)});hit.addEventListener('pointerleave',()=>t.style.opacity=0);svg.appendChild(hit)})};
 draw();let rt;addEventListener('resize',()=>{clearTimeout(rt);rt=setTimeout(draw,120)})}

/* waterfall. opts: steps[{label,value,kind:'total'|'delta'}], fmt, height */
function waterfall(box,o){let svg=box.querySelector('svg');if(!svg){svg=el('svg',{});box.appendChild(svg)}const t=tip(box);
 const draw=()=>{const W=Math.max(260,box.clientWidth),sm=W<620,H=o.height||(sm?260:300),T=22,B=sm?48:34,L=sm?40:52,R=8;svg.setAttribute('viewBox','0 0 '+W+' '+H);svg.setAttribute('height',H);svg.textContent='';
  let run=0;const bars=o.steps.map(s=>{if(s.kind==='total'){run=s.value;return{s,a:0,b:s.value}}const a=run;run+=s.value;return{s,a,b:run}});
  const hi=Math.max(...bars.map(b=>Math.max(b.a,b.b)))*1.08,Y=v=>T+(hi-v)/hi*(H-T-B);
  niceTicks(0,hi,4).forEach(v=>{svg.appendChild(el('line',{x1:L,x2:W-R,y1:Y(v),y2:Y(v),stroke:v?'#E6EAE8':'#9AA8A3'}));svg.appendChild(txt(L-8,Y(v)+4,o.fmt(v),{'text-anchor':'end'}))});
  const n=bars.length,slot=(W-L-R)/n,bw=Math.min(70,slot*.62);
  bars.forEach((b,i)=>{const x=L+slot*i+(slot-bw)/2,top=Math.max(b.a,b.b),bot=Math.min(b.a,b.b),c=b.s.kind==='total'?'#0E3B30':(b.s.value>=0?'#118A5E':'#C28A2C');
   svg.appendChild(el('rect',{x,y:Y(top),width:bw,height:Math.max(1.5,Y(bot)-Y(top)),fill:c,rx:3}));
   if(i<n-1)svg.appendChild(el('line',{x1:x+bw,x2:x+slot,y1:Y(b.b),y2:Y(b.b),stroke:'#9AA8A3','stroke-dasharray':'3 3'}));
   svg.appendChild(txt(x+bw/2,Y(top)-7,(b.s.kind==='total'?'':(b.s.value>=0?'+':'−'))+o.fmt(Math.abs(b.s.value)),{'text-anchor':'middle',style:'font-weight:600;fill:#0E2A23'}));
   const words=b.s.label.split(' '),lines=sm&&words.length>1?[words.slice(0,Math.ceil(words.length/2)).join(' '),words.slice(Math.ceil(words.length/2)).join(' ')]:[b.s.label];
   lines.forEach((ln,k)=>svg.appendChild(txt(x+bw/2,H-(sm?30:14)+k*14,ln,{'text-anchor':'middle'})));
   const hit=el('rect',{x:L+slot*i,y:0,width:slot,height:H,fill:'transparent'});hit.addEventListener('pointerenter',()=>{fill(t,b.s.label,[[b.s.kind==='total'?'value':'change',c,(b.s.kind==='total'?'':(b.s.value>=0?'+':'−'))+o.fmt(Math.abs(b.s.value))]].concat(b.s.note?[['',c,b.s.note]]:[]));t.style.opacity=1;place(t,x+bw/2,W)});hit.addEventListener('pointerleave',()=>t.style.opacity=0);svg.appendChild(hit)})};
 draw();let rt;addEventListener('resize',()=>{clearTimeout(rt);rt=setTimeout(draw,120)})}
/* horizontal stacked bars. opts: rows[{label,parts[{name,value,color}]}], fmt */
function stack(box,o){let svg=box.querySelector('svg');if(!svg){svg=el('svg',{});box.appendChild(svg)}const t=tip(box);
 const draw=()=>{const W=Math.max(260,box.clientWidth),sm=W<560,rh=sm?44:52,gap=26,L=sm?70:90,R=8,T=4,H=T+o.rows.length*(rh+gap);svg.setAttribute('viewBox','0 0 '+W+' '+H);svg.setAttribute('height',H);svg.textContent='';
  const mx=Math.max(...o.rows.map(r=>r.parts.reduce((a,p)=>a+p.value,0))),X=v=>v/mx*(W-L-R);
  o.rows.forEach((r,i)=>{const y=T+i*(rh+gap);svg.appendChild(txt(0,y+rh/2+4,r.label,{style:'font-weight:600;fill:#0E2A23;font-size:13px'}));let x=L;
   r.parts.forEach(p=>{const w=X(p.value);svg.appendChild(el('rect',{x:x,y,width:Math.max(1,w-2),height:rh,fill:p.color}));const fg=p.light?'#0E2A23':'#fff';
    if(w>(sm?62:90)){svg.appendChild(txt(x+10,y+rh/2-3,p.name,{style:'fill:'+fg+';font-size:12.5px'}));svg.appendChild(txt(x+10,y+rh/2+13,o.fmt(p.value),{style:'fill:'+fg+';font-weight:600;font-size:13px'}))}
    const hit=el('rect',{x,y,width:w,height:rh,fill:'transparent'});const cx=x+w/2;hit.addEventListener('pointerenter',()=>{fill(t,r.label,[[p.name,p.color,o.fmt(p.value)]]);t.style.opacity=1;t.style.top=(y-6)+'px';place(t,cx,W)});hit.addEventListener('pointerleave',()=>t.style.opacity=0);svg.appendChild(hit);x+=w})})};
 draw();let rt;addEventListener('resize',()=>{clearTimeout(rt);rt=setTimeout(draw,120)})}
window.MBD={bar,line,waterfall,stack};

})();
