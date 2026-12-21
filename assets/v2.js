/* v2 page behaviour: sub-navigation highlight and the newsletter list (Substack feed, with a built-in fallback). */
(()=>{
 'use strict';
 const nav=document.querySelector('.subnav');
 if(nav&&'IntersectionObserver' in window){
  const links=[...nav.querySelectorAll('a[href^="#"]')];
  const map=new Map(links.map(a=>[a.getAttribute('href').slice(1),a]));
  const io=new IntersectionObserver(es=>{
   es.forEach(e=>{if(e.isIntersecting){links.forEach(l=>l.classList.remove('on'));map.get(e.target.id)?.classList.add('on');}});
  },{rootMargin:'-35% 0px -55% 0px'});
  map.forEach((_,id)=>{const s=document.getElementById(id);if(s)io.observe(s);});
 }
 const list=document.getElementById('brief-list');
 if(!list)return;
 const FEED='https://api.rss2json.com/v1/api.json?rss_url='+encodeURIComponent('https://marketbriefdaily.substack.com/feed');
 const strip=s=>{const d=document.createElement('div');d.innerHTML=s||'';return (d.textContent||'').trim();};
 fetch(FEED,{cache:'no-store'}).then(r=>r.ok?r.json():Promise.reject()).then(j=>{
  if(!j||j.status!=='ok'||!j.items||!j.items.length)return;
  const frag=document.createDocumentFragment();
  j.items.slice(0,6).forEach(it=>{
   const li=document.createElement('li'),a=document.createElement('a');
   a.className='item';a.href=it.link;a.target='_blank';a.rel='noopener noreferrer';
   const m=document.createElement('span');m.className='meta';
   m.textContent=new Date(it.pubDate.replace(' ','T')+'Z').toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric'});
   const h=document.createElement('h3');h.textContent=it.title;
   const g=document.createElement('span');g.className='go';g.setAttribute('aria-hidden','true');g.textContent='→';
   const p=document.createElement('p');const t=strip(it.description);p.textContent=t.length>170?t.slice(0,167).trimEnd()+'...':t;
   a.append(m,h,g,p);li.appendChild(a);frag.appendChild(li);
  });
  list.replaceChildren(frag);
 }).catch(()=>{});
})();
