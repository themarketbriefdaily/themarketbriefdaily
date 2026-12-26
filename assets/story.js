/* Home page: the six research steps. On wide screens one panel stays in view and changes as you scroll. */
(() => {
const box = document.querySelector('.stg'); if (!box) return;
const li = [...box.querySelectorAll('.stl>li')], fig = li.map(x => x.querySelector('figure')), pane = box.querySelector('.stv'), wide = matchMedia('(min-width:1001px) and (min-height:560px)');
const on = i => { li.forEach((x, k) => x.classList.toggle('on', k === i)); fig.forEach((f, k) => f.classList.toggle('on', k === i)); };
let io;
const set = () => { if (io) io.disconnect(); box.classList.toggle('pin', wide.matches);
  if (wide.matches) { pane.append(...fig); on(0); io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) on(li.indexOf(e.target)); }), { rootMargin: '-48% 0px -48% 0px' }); li.forEach(x => io.observe(x)); }
  else { li.forEach((x, k) => { x.append(fig[k]); x.classList.add('on'); fig[k].classList.remove('on'); }); io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add('on'); io.unobserve(e.target); } }), { threshold: .35 }); fig.forEach(f => io.observe(f)); } };
wide.addEventListener('change', set); set();
let t = 0; const line = () => { t = 0; const r = box.querySelector('.stl').getBoundingClientRect(); box.style.setProperty('--p', Math.max(0, Math.min(1, (innerHeight / 2 - r.top) / r.height)).toFixed(3)); };
addEventListener('scroll', () => { t ||= requestAnimationFrame(line); }, { passive: true }); line();
})();
