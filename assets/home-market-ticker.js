// Existing read-only quote endpoint, presented in the original straight market strip.
(()=>{
 'use strict';
 const track=document.getElementById('tbpTickerTrack'),status=document.getElementById('restored-quote-status');
 let loading=false,lastTime=null;
 const number=new Intl.NumberFormat('en-GB',{minimumFractionDigits:2,maximumFractionDigits:2});
 async function refresh(){
  if(loading||!track)return;loading=true;
  try{
   const response=await fetch('/api/market/quotes',{cache:'no-store',signal:AbortSignal.timeout(30000)}),data=await response.json();
   if(!response.ok||!data.items?.length)throw Error('No quotes');
   const build=()=>data.items.map(item=>{
    const node=document.createElement('span');node.className='tbp-ticker-item';
    const label=document.createElement('span');label.className='sym';label.textContent=item.label;
    const price=document.createElement('span');price.textContent=Number.isFinite(item.price)?number.format(item.price):'Unavailable';
    const change=document.createElement('span'),valid=Number.isFinite(item.changePercent);
    change.className=valid?(item.changePercent>0?'pos':item.changePercent<0?'neg':'neut'):'neut';
    change.textContent=valid?(item.changePercent>=0?'+':'')+item.changePercent.toFixed(2)+'%':'Change unavailable';
    node.append(label,price,change);return node;
   });
   const first=build(),repeat=build();repeat.forEach(n=>n.setAttribute('aria-hidden','true'));track.replaceChildren(...first,...repeat);
   lastTime=data.fetchedAt;status.textContent=(data.stale?'Stale quotes':'Yahoo Finance quotes')+' · retrieved '+new Date(lastTime).toLocaleString('en-GB',{timeZone:'UTC',hour:'2-digit',minute:'2-digit'})+' UTC · exchange delays vary';
  }catch{
   if(!lastTime)track.textContent='Market quotes temporarily unavailable';
   status.textContent=lastTime?'Refresh unavailable · previous quotes retained':'Quote feed unavailable · no estimated prices';
  }finally{loading=false;}
 }
 refresh();const timer=setInterval(()=>{if(!document.hidden)refresh();},60000);
 document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh();});
 addEventListener('pagehide',e=>{if(!e.persisted)clearInterval(timer);});
 const video=document.querySelector('.tbp-video-hero video'),pause=document.getElementById('home-film-pause');
 if(video&&pause){
  const set=()=>{pause.textContent=video.paused?'Play film ▷':'Pause film Ⅱ';pause.setAttribute('aria-pressed',String(video.paused));pause.setAttribute('aria-label',video.paused?'Play introduction film':'Pause introduction film');};
  pause.addEventListener('click',()=>{if(video.paused)video.play().catch(()=>{});else video.pause();});
  video.addEventListener('play',set);video.addEventListener('pause',set);
  if(matchMedia('(prefers-reduced-motion: reduce)').matches&&new URLSearchParams(location.search).get('motion')!=='full')video.pause();set();
 }
})();
