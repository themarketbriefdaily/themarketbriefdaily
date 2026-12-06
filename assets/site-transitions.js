/* Same-origin page choreography. Native navigation, links and history stay intact. */
(()=>{
 'use strict';
 const root=document.documentElement,key='mbd-page-journey',lifetime=15000;
 const reduced=()=>matchMedia('(prefers-reduced-motion:reduce)').matches;
 const fullPreview=()=>new URLSearchParams(location.search).get('motion')==='full';
 const path=url=>new URL(url,location.href).pathname.replace(/\/index\.html$/,'/');
 const rank=url=>{const p=path(url);return p==='/'?0:p==='/investment-research.html'||p.startsWith('/funds/')||p.startsWith('/quant/')?1:p==='/posts.html'||p.startsWith('/posts/')?2:p.startsWith('/aurora/')?3:p.startsWith('/education')||p.startsWith('/courses/')?4:p==='/about.html'||p.startsWith('/project-')?5:6;};
 function direction(from,to){return rank(to)>=rank(from)?'up':'down';}
 function apply(journey){
  root.dataset.mbdArrival='true';root.dataset.navigationDirection=journey.direction;
  root.dataset.navigationFrom=path(journey.from);root.dataset.navigationTo=path(journey.to);
  root.style.setProperty('--mbd-exit-y',journey.direction==='up'?'-100%':'100%');
  root.style.setProperty('--mbd-enter-y',journey.direction==='up'?'100%':'-100%');
  root.classList.toggle('mbd-navigation-full',fullPreview());
 }
 function takeArrival(){
  try{
   const value=sessionStorage.getItem(key);if(!value)return null;
   sessionStorage.removeItem(key);const journey=JSON.parse(value);
   if(Date.now()-journey.at<0||Date.now()-journey.at>lifetime||new URL(journey.to).origin!==location.origin||path(journey.to)!==path(location.href))return null;
   apply(journey);return journey;
  }catch{return null;}
 }
 takeArrival();
 function remember(to){
  try{const target=new URL(to,location.href);if(target.origin!==location.origin||path(target.href)===path(location.href))return;
   sessionStorage.setItem(key,JSON.stringify({from:location.href,to:target.href,direction:direction(location.href,target.href),at:Date.now()}));
  }catch{/* Storage restrictions never block a real link. */}
 }
 document.addEventListener('click',event=>{
  if(event.defaultPrevented||event.button!==0||event.metaKey||event.ctrlKey||event.shiftKey||event.altKey)return;
  const link=event.target.closest?.('a[href]');if(!link||link.hasAttribute('download')||(link.target&&link.target!=='_self'))return;
  const target=new URL(link.href,location.href);if(!/^https?:$/.test(target.protocol))return;
  // Carry only the owner's explicit animation preview between internal pages.
  if(fullPreview()&&target.origin===location.origin&&path(target.href)!==path(location.href)){target.searchParams.set('motion','full');link.href=target.href;}
  remember(link.href);
 });
 addEventListener('pageswap',event=>{
  const to=event.activation?.entry?.url;if(to)remember(to);
 });
 addEventListener('pagereveal',event=>{
  // This also covers restored documents, whose head bootstrap does not rerun.
  takeArrival();
  const transition=event.viewTransition;if(!transition)return;
  transition.ready.catch(()=>{});
  if(reduced()&&!fullPreview()){transition.skipTransition();root.dataset.navigationState='reduced-motion';return;}
  root.dataset.navigationState='entering';
  transition.ready.then(()=>{root.dataset.navigationState='sliding';}).catch(()=>{});
  transition.finished.then(()=>{root.dataset.navigationState='complete';},()=>{root.dataset.navigationState='complete';});
 });
})();
