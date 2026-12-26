/* Site-wide interface: menu, header on scroll, reading progress, section jump, quick search. */
(()=>{const $=(s,r=document)=>r.querySelector(s),b=$('.mb'),m=$('#menu'),H=$('.hdr'),root=document.documentElement;if(!b||!m)return;
const mk=(t,c,h)=>{const e=document.createElement(t);if(c)e.className=c;if(h)e.innerHTML=h;return e};
/* menu */
const set=o=>{b.setAttribute('aria-expanded',o);b.textContent=o?'Close':'Menu';root.classList.toggle('menu-open',o)};
b.addEventListener('click',()=>set(b.getAttribute('aria-expanded')!=='true'));
m.addEventListener('click',e=>{if(e.target.closest('a'))set(false)});
addEventListener('keydown',e=>{if(e.key!=='Escape')return;if(b.getAttribute('aria-expanded')==='true'){set(false);b.focus()}
 const mi=document.activeElement&&document.activeElement.closest('.mi');if(mi)mi.querySelector('.top').focus();m.classList.add('shut')});
m.addEventListener('mouseover',e=>{if(!e.target.closest('.dd'))m.classList.remove('shut')});m.addEventListener('focusin',e=>{if(!e.target.classList.contains('top'))m.classList.remove('shut')});
/* header returns when scrolling up; progress line on long pages */
const long=!$('.stg')&&document.body.scrollHeight>innerHeight*3.5,bar=long?mk('div','prog'):null;if(bar){bar.setAttribute('aria-hidden','true');document.body.appendChild(bar)}
let last=scrollY,tick=false;
const on=()=>{tick=false;const y=scrollY,up=y<last-4,dn=y>last+4;
 if(up||y<420)root.classList.remove('away');else if(dn&&!document.querySelector('.tk-bar'))root.classList.add('away');
 if(up||dn)last=y;if(bar)bar.style.transform='scaleX('+Math.min(1,y/(document.documentElement.scrollHeight-innerHeight))+')'};
addEventListener('scroll',()=>{if(!tick){tick=true;requestAnimationFrame(on)}},{passive:true});
H.addEventListener('focusin',()=>root.classList.remove('away'));
/* section jump on small screens */
const L=[...document.querySelectorAll('.toc a,.ptoc a')].filter(a=>(a.getAttribute('href')||'').startsWith('#'));
if(L.length>2){const j=mk('div','jump'),bt=mk('button','','Sections'),li=mk('nav','');bt.type='button';bt.setAttribute('aria-expanded','false');li.setAttribute('aria-label','Sections on this page');li.hidden=true;
 L.forEach(a=>{const c=mk('a');c.href=a.getAttribute('href');c.textContent=a.textContent;li.appendChild(c)});
 const op=o=>{li.hidden=!o;bt.setAttribute('aria-expanded',o);bt.textContent=o?'Close':'Sections'};
 bt.addEventListener('click',()=>op(li.hidden));li.addEventListener('click',()=>op(false));document.addEventListener('click',e=>{if(!j.contains(e.target))op(false)});
 addEventListener('keydown',e=>{if(e.key==='Escape'&&!li.hidden){op(false);bt.focus()}});
 j.append(li,bt);document.body.appendChild(j);const f=$('footer');new IntersectionObserver(x=>j.classList.toggle('off',x[0].isIntersecting)).observe(f);
 const top=$('.phead');if(top)new IntersectionObserver(x=>j.classList.toggle('pre',x[0].isIntersecting)).observe(top)}
/* article contents highlight */
const PT=[...document.querySelectorAll('.ptoc a')];if(PT.length){const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting)PT.forEach(a=>a.classList.toggle('on',a.getAttribute('href')==='#'+e.target.id))}),{rootMargin:'-15% 0px -70% 0px'});PT.forEach(a=>{const t=document.getElementById(a.getAttribute('href').slice(1));if(t)io.observe(t)})}
/* wide tables can be scrolled by keyboard */
document.querySelectorAll('.scroll').forEach(s=>{if(s.scrollWidth>s.clientWidth+4&&!s.hasAttribute('tabindex')){s.tabIndex=0;s.setAttribute('role','region');s.setAttribute('aria-label','Table, scrolls sideways')}});
/* quick search */
const sl=$('.menu .sr');if(!sl||location.pathname.startsWith('/search'))return;
let dlg,inp,res,msg,cur=-1;
const ready=()=>new Promise((ok,no)=>{if(window.MBDSearch)return ok();const s=mk('script');s.src='/assets/search.js?v=8';s.onload=ok;s.onerror=no;document.head.appendChild(s)}).then(()=>MBDSearch.load());
const pick=i=>{const a=[...res.children];cur=a.length?(i+a.length)%a.length:-1;a.forEach((x,k)=>x.classList.toggle('on',k===cur));if(cur>=0)a[cur].scrollIntoView({block:'nearest'})};
const draw=()=>{if(!window.MBDSearch)return;const q=inp.value,h=MBDSearch.find(q,8);cur=-1;
 res.innerHTML=h.map(p=>`<a href="${p.u}"><b>${MBDSearch.mark(p.t,q)}</b><span>${MBDSearch.esc(p.s)}</span><p>${MBDSearch.mark(p.d,q)}</p></a>`).join('');
 msg.innerHTML=!q.trim()?'Type to search. Arrow keys to move, Enter to open.':h.length?`<a href="/search.html?q=${encodeURIComponent(q.trim())}">See all results</a>`:'Nothing found. Try a shorter or more general word.';if(h.length)pick(0)};
const open=()=>{if(!dlg){dlg=mk('dialog','qs','<form method="dialog"><label class="vh" for="qsi">Search the site</label><input id="qsi" type="search" autocomplete="off" placeholder="Search research, lessons and terms"><button value="x">Close</button></form><div class="qr"></div><p class="qm" aria-live="polite"></p>');
  document.body.appendChild(dlg);inp=$('input',dlg);res=$('.qr',dlg);msg=$('.qm',dlg);inp.addEventListener('input',draw);
  inp.addEventListener('keydown',e=>{if(e.key==='ArrowDown'){e.preventDefault();pick(cur+1)}else if(e.key==='ArrowUp'){e.preventDefault();pick(cur-1)}else if(e.key==='Enter'){e.preventDefault();const a=res.children[cur];if(a)a.click()}});
  dlg.addEventListener('click',e=>{if(e.target===dlg||e.target.closest('a'))dlg.close()})}
 set(false);dlg.showModal();inp.select();msg.textContent='Loading';ready().then(draw).catch(()=>{msg.innerHTML='Search could not load. <a href="/search.html">Open the search page</a>'})};
sl.addEventListener('click',e=>{if(e.metaKey||e.ctrlKey||e.shiftKey||!window.HTMLDialogElement)return;e.preventDefault();open()});sl.title='Search (press /)';
addEventListener('keydown',e=>{const t=e.target,ty=t.isContentEditable||/^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName);if((e.key==='/'&&!ty&&!e.ctrlKey&&!e.metaKey)||((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k')){e.preventDefault();if(!dlg||!dlg.open)open()}});
})();

/* Coloured table cells: use whichever of dark or white text is easier to read. */
addEventListener('load',()=>document.querySelectorAll('td[style*="background"]').forEach(t=>{const m=getComputedStyle(t).backgroundColor.match(/[\d.]+/g);if(!m||m[3]==='0')return;const a=m[3]==null?1:+m[3],l=m.slice(0,3).map(v=>(v*a+255*(1-a))/255).map(x=>x<=.03928?x/12.92:((x+.055)/1.055)**2.4),L=.2126*l[0]+.7152*l[1]+.0722*l[2];t.style.color=1.05/(L+.05)>(L+.05)/.0552?'#fff':'#0B1736'}));
