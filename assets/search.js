/* Shared by search.html and the quick search box. */
window.MBDSearch=(()=>{let D=null,P=null;
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const load=()=>P||(P=fetch('/data/search-index.json').then(r=>{if(!r.ok)throw 0;return r.json()}).then(d=>{D=d}).catch(e=>{P=null;throw e}));
const rank={Research:5,'Live data':4,About:2,Home:-4};
function find(q,max){const w=q.trim().toLowerCase().split(/\s+/).filter(Boolean);if(!w.length||!D)return[];
 return D.map(p=>{let s=0;const t=p.t.toLowerCase(),d=p.d.toLowerCase(),h=p.h.toLowerCase(),b=' '+(p.b||'');
  for(const x of w){const v=(t.includes(x)?8:0)+(d.includes(x)?3:0)+(h.includes(x)?3:0)+(b.includes(' '+x)?2:0);if(!v)return null;s+=v}
  if(t===w.join(' '))s+=20;return{p,s:s+(rank[p.s]||0)}}).filter(Boolean).sort((a,b)=>b.s-a.s).slice(0,max||30).map(x=>x.p)}
const mark=(s,q)=>{let o=esc(s);q.trim().split(/\s+/).filter(x=>x.length>1).forEach(x=>{o=o.replace(new RegExp('('+esc(x).replace(/[.*+?^${}()|[\]\\]/g,'\\$&')+')(?![^<]*>)(?![^&]{0,5};)','ig'),'<mark>$1</mark>')});return o};
return{load,find,mark,esc}})();
