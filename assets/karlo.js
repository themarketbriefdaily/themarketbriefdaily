// Local presentation only. No account data, trading state or external API calls.
const buttons=[...document.querySelectorAll('[data-project-filter]')];
const projects=[...document.querySelectorAll('[data-project-category]')];
buttons.forEach(button=>button.addEventListener('click',()=>{
 const filter=button.dataset.projectFilter;
 buttons.forEach(b=>b.setAttribute('aria-pressed',String(b===button)));
 projects.forEach(card=>card.hidden=filter!=='all'&&!card.dataset.projectCategory.split(' ').includes(filter));
 const count=projects.filter(card=>!card.hidden).length;
 document.querySelector('[data-project-count]').textContent=`${count} project${count===1?'':'s'} shown`;
}));
