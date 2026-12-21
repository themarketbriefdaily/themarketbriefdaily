/* Menu button on small screens; Escape closes menus. */
(()=>{const b=document.querySelector('.mb'),m=document.getElementById('menu');if(!b||!m)return;
const set=o=>{b.setAttribute('aria-expanded',o);b.textContent=o?'Close':'Menu';document.documentElement.classList.toggle('menu-open',o)};
b.addEventListener('click',()=>set(b.getAttribute('aria-expanded')!=='true'));
m.addEventListener('click',e=>{if(e.target.closest('a'))set(false)});
addEventListener('keydown',e=>{if(e.key!=='Escape')return;if(b.getAttribute('aria-expanded')==='true'){set(false);b.focus()}
 const mi=document.activeElement&&document.activeElement.closest('.mi');if(mi)mi.querySelector('.top').focus();m.classList.add('shut')});
m.addEventListener('mouseover',e=>{if(!e.target.closest('.dd'))m.classList.remove('shut')});m.addEventListener('focusin',e=>{if(!e.target.classList.contains('top'))m.classList.remove('shut')});
})();
