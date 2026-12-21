/* Intro loader: a small original cat hops over candlesticks while the page loads.
 * Shown once per browser session, skippable, silent for reduced-motion visitors.
 * Dependency-free. A CSS fail-open deadline also releases the page if this script fails mid-run.
 */
(()=>{
 'use strict';
 if(window.__mbdIntroInstalled)return;
 window.__mbdIntroInstalled=true;
 const root=document.documentElement;
 const force=new URLSearchParams(location.search).get('intro')==='full';
 let seen=false;
 try{seen=sessionStorage.getItem('mbd-cat-seen')==='1';}catch(e){}
 const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
 if(!force&&(seen||reduced))return; /* leave the page visible; overlay stays display:none */
 root.classList.add('mbd-loader-enabled');
 const NS='http://www.w3.org/2000/svg';
 const CAT='<svg viewBox="0 0 48 32" width="48" height="32" aria-hidden="true" focusable="false">'
  +'<path d="M11 15C4 14 2 8 6 4" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round"/>'
  +'<ellipse cx="22" cy="16" rx="13" ry="6.5" fill="currentColor"/>'
  +'<circle cx="37" cy="12" r="6" fill="currentColor"/>'
  +'<path d="M33 9 34 3 38 7ZM37 7 41 3 42 10Z" fill="currentColor"/>'
  +'<path d="M30 20 39 25M14 20 6 26" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round"/>'
  +'<circle cx="39.5" cy="11" r="1.1" fill="#faf9f6"/></svg>';
 const HURDLES=[{p:.27,up:false,h:11},{p:.52,up:true,h:15},{p:.77,up:false,h:9}];
 function init(){
  const overlay=document.getElementById('mbd-loader');if(!overlay)return;
  if(root.dataset.mbdArrival){overlay.hidden=true;return;}
  const personal=location.pathname==='/about.html';
  overlay.textContent='';
  overlay.setAttribute('role','dialog');overlay.setAttribute('aria-modal','true');
  overlay.setAttribute('aria-label','Loading '+(personal?'Karlo Weeks':'The Market Brief Daily'));
  const wrap=document.createElement('div');wrap.className='cat-wrap';
  const name=document.createElement('p');name.className='cat-name';name.textContent=personal?'Karlo Weeks':'The Market Brief Daily';
  const stage=document.createElement('div');stage.className='cat-stage';
  const cat=document.createElement('div');cat.className='cat-cat';cat.innerHTML=CAT;
  const track=document.createElement('div');track.className='cat-track';
  const fill=document.createElement('div');fill.className='cat-fill';track.appendChild(fill);
  HURDLES.forEach(h=>{
   const c=document.createElement('span');c.className='cat-candle '+(h.up?'is-up':'is-down');
   c.style.left=(h.p*100)+'%';c.style.height=h.h+'px';stage.appendChild(c);
  });
  stage.append(track,cat);
  const status=document.createElement('p');status.className='cat-status';status.setAttribute('aria-live','polite');status.textContent='Loading the markets';
  const skip=document.createElement('button');skip.type='button';skip.className='cat-skip';skip.textContent='Skip';
  wrap.append(name,stage,status,skip);overlay.appendChild(wrap);
  const previous=document.activeElement;
  let done=false,frame=0,observer=null,fail=0;
  const DURATION=2100,start=performance.now();
  function finish(){
   if(done)return;done=true;cancelAnimationFrame(frame);clearTimeout(fail);observer?.disconnect();
   document.removeEventListener('keydown',keys,true);
   try{sessionStorage.setItem('mbd-cat-seen','1');}catch(e){}
   overlay.classList.add('mbd-intro-exit');overlay.setAttribute('aria-hidden','true');overlay.removeAttribute('aria-modal');
   if(overlay.contains(document.activeElement)&&previous&&previous!==document.body&&previous.isConnected)previous.focus({preventScroll:true});
   setTimeout(()=>{overlay.hidden=true;},450);
  }
  function keys(e){if(done)return;if(e.key==='Escape'){e.preventDefault();finish();}else if(e.key==='Tab'){e.preventDefault();skip.focus({preventScroll:true});}}
  skip.addEventListener('click',finish,{once:true});document.addEventListener('keydown',keys,true);
  skip.focus({preventScroll:true});
  addEventListener('pageshow',e=>{if(e.persisted)finish();},{once:true});
  fail=setTimeout(finish,5300);
  const ease=t=>t<.5?2*t*t:1-Math.pow(-2*t+2,2)/2;
  function tick(now){
   if(done)return;
   const t=Math.min(1,(now-start)/DURATION),p=ease(t);
   const w=stage.clientWidth-48;
   let y=0,tilt=0;
   for(const h of HURDLES){const d=(p-h.p)/.075;if(Math.abs(d)<1){y=Math.max(y,(h.h+17)*(1-d*d));tilt=d*16;}}
   cat.style.transform='translate('+(p*w).toFixed(1)+'px,'+(-y-1).toFixed(1)+'px) rotate('+tilt.toFixed(1)+'deg)';
   fill.style.width=(p*100).toFixed(1)+'%';
   if(t<1){frame=requestAnimationFrame(tick);return;}
   status.textContent='Landed.';
   const fontReady=document.fonts?.ready||Promise.resolve();
   Promise.race([fontReady,new Promise(r=>setTimeout(r,900))]).then(()=>{
    setTimeout(()=>{
     if(done)return;const scene=document.getElementById('loader');
     if(!scene||scene.classList.contains('is-ready')){finish();return;}
     observer=new MutationObserver(()=>{if(scene.classList.contains('is-ready'))finish();});
     observer.observe(scene,{attributes:true,attributeFilter:['class']});
    },380);
   });
  }
  frame=requestAnimationFrame(tick);
 }
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init,{once:true});else init();
})();
