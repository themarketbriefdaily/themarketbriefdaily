/* Global menu behavior. Link content is generated from config/site-navigation.json. */
(function(){
 'use strict';
 const toggle=document.querySelector('.mbd-menu-toggle'),panel=document.getElementById('mbd-mobile-navigation');
 if(!toggle||!panel)return;
 const desktop=matchMedia('(min-width:1180px)');
 const close=(focus=false)=>{panel.hidden=true;document.body.classList.remove('mbd-menu-open');toggle.setAttribute('aria-expanded','false');toggle.setAttribute('aria-label','Open site menu');if(focus)toggle.focus();};
 const open=()=>{panel.hidden=false;document.body.classList.add('mbd-menu-open');toggle.setAttribute('aria-expanded','true');toggle.setAttribute('aria-label','Close site menu');panel.querySelector('a')?.focus();};
 toggle.addEventListener('click',()=>panel.hidden?open():close(true));
 panel.addEventListener('click',e=>{if(e.target.closest('a'))close();});
 document.addEventListener('keydown',e=>{
  if(panel.hidden)return;
  if(e.key==='Escape'){e.preventDefault();close(true);return;}
  if(e.key==='Tab'){
   const links=[...panel.querySelectorAll('a[href]')],first=links[0],last=links.at(-1);
   if(e.shiftKey&&document.activeElement===first){e.preventDefault();last.focus();}
   else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first.focus();}
  }
 });
 document.addEventListener('click',e=>{if(!panel.hidden&&!panel.contains(e.target)&&!toggle.contains(e.target))close();});
 desktop.addEventListener('change',()=>{if(desktop.matches)close();});
 addEventListener('pageshow',()=>close());
})();
