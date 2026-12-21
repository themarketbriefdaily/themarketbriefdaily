(()=>{
 'use strict';
 const cards=[...document.querySelectorAll('.ir-project')],buttons=[...document.querySelectorAll('[data-filter]')],search=document.querySelector('#ir-search'),status=document.querySelector('#ir-results'),empty=document.querySelector('.ir-no-results');
 let category='all';
 const hero=document.querySelector('.ir-hero-copy'),rising=[...document.querySelectorAll('.ir-section-heading,.ir-approach,.ir-project,.ir-feature,.ir-standards,.ir-personal-work')];
 const reduced=matchMedia('(prefers-reduced-motion:reduce)');let riseFrame=0;
 const content=[...document.querySelectorAll('[data-ir-content]')],common=document.querySelector('[data-ir-common]');
 function reveal(id,{scroll=true,reset=false,history=true}={}){
  const section=content.find(element=>element.id===id);if(!section)return;
  content.forEach(element=>element.hidden=element!==section);common.hidden=false;
  if(reset){category='all';search.value='';filter();}
  document.querySelectorAll('[data-ir-section-link]').forEach(link=>{if(link.dataset.irSectionLink===id)link.setAttribute('aria-current','true');else link.removeAttribute('aria-current');});
  if(history)window.history.pushState(null,'','#'+id);
  requestAnimationFrame(()=>{queueRise();if(scroll){const heading=section.querySelector('h2');heading?.setAttribute('tabindex','-1');heading?.focus({preventScroll:true});section.scrollIntoView({behavior:reduced.matches?'instant':'smooth',block:'start'});}});
 }
 function menu(){content.forEach(section=>section.hidden=true);common.hidden=true;window.history.pushState(null,'','#section-orbit');requestAnimationFrame(()=>document.getElementById('section-orbit').scrollIntoView({behavior:reduced.matches?'instant':'smooth',block:'start'}));}
 document.querySelectorAll('a[href="#research-approaches"],a[href="#research-library"],a[href="#ir-aurora"]').forEach(link=>link.addEventListener('click',event=>{event.preventDefault();reveal(link.hash.slice(1),{reset:!link.hasAttribute('data-select-category')});}));
 document.querySelectorAll('[data-ir-menu-return]').forEach(link=>link.addEventListener('click',event=>{event.preventDefault();menu();}));
 document.addEventListener('ir:select-section',event=>reveal(event.detail.id,{reset:true}));
 addEventListener('popstate',()=>{const id=location.hash.slice(1);if(content.some(section=>section.id===id))reveal(id,{history:false});else{content.forEach(section=>section.hidden=true);common.hidden=true;queueRise();}});
 const initial=location.hash.slice(1);if(content.some(section=>section.id===initial))reveal(initial,{history:false});else{content.forEach(section=>section.hidden=true);common.hidden=true;}
 rising.forEach(element=>element.setAttribute('data-ir-rise',''));
 function rise(){
  riseFrame=0;
  hero.style.transform=`translate3d(0,${-Math.max(0,scrollY)}px,0)`;
  hero.style.opacity='1';hero.inert=hero.getBoundingClientRect().bottom<=0;
  for(const element of rising){
   if(element.hidden)continue;
   const old=Number(element.dataset.riseOffset||0),rect=element.getBoundingClientRect();
   const top=rect.top-old,progress=Math.max(0,Math.min(1,(top+rect.height)/(innerHeight+rect.height)));
   const offset=reduced.matches?0:(progress-.5)*110;
   element.style.setProperty('--ir-rise',offset.toFixed(2)+'px');element.dataset.riseOffset=String(offset);
  }
 }
 function queueRise(){if(!riseFrame)riseFrame=requestAnimationFrame(rise);}
 addEventListener('scroll',queueRise,{passive:true});addEventListener('resize',queueRise);
 reduced.addEventListener('change',queueRise);document.fonts?.ready.then(queueRise);
 function filter(){
  const query=search.value.trim().toLocaleLowerCase();let count=0;
  for(const card of cards){card.hidden=!(category==='all'||card.dataset.category===category)||!card.textContent.toLocaleLowerCase().includes(query);if(!card.hidden)count++;}
  buttons.forEach(button=>button.setAttribute('aria-pressed',String(button.dataset.filter===category)));
  status.textContent=count+' '+(count===1?'model or strategy':'models and strategies');empty.hidden=count>0;
  queueRise();
 }
 buttons.forEach(button=>button.addEventListener('click',()=>{category=button.dataset.filter;filter();}));
 search.addEventListener('input',filter);
 document.querySelectorAll('[data-select-category]').forEach(link=>link.addEventListener('click',()=>{category=link.dataset.selectCategory;search.value='';filter();}));
 if(matchMedia('(hover:hover) and (prefers-reduced-motion:no-preference)').matches){
  document.querySelectorAll('.ir-approach').forEach(card=>{
   card.addEventListener('pointermove',event=>{const r=card.getBoundingClientRect();card.style.setProperty('--rx',((.5-(event.clientY-r.top)/r.height)*4).toFixed(2)+'deg');card.style.setProperty('--ry',(((event.clientX-r.left)/r.width-.5)*6).toFixed(2)+'deg');});
   card.addEventListener('pointerleave',()=>{card.style.removeProperty('--rx');card.style.removeProperty('--ry');});
  });
 }
 filter();
})();
