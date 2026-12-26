/* What the price assumes: how fast profit has to grow for a share to earn the return you ask for. */
(() => {
const get = u => fetch(u).then(r => { if (!r.ok) throw u; return r.json(); }), DAY = 864e5;
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const SY = { GBP: '£', USD: '$', EUR: '€' }, num = (v, d) => Math.abs(v).toLocaleString('en-GB', { minimumFractionDigits: d, maximumFractionDigits: d });
const px = (v, c) => SY[c] + num(v, v >= 1000 ? 0 : 2), bn = (m, c) => (m < 0 ? '−' : '') + SY[c] + (Math.abs(m) >= 1e6 ? num(m / 1e6, 1) + 'tn' : Math.abs(m) >= 1e4 ? num(m / 1e3, 0) + 'bn' : Math.abs(m) >= 1e3 ? num(m / 1e3, 1) + 'bn' : num(m, 0) + 'm');
const pc = v => (v < 0 && Math.round(v * 100) ? '−' : '') + num(v * 100, 0) + '%', poss = n => n + (/s$/.test(n) ? "'" : "'s");
let D; const DEF = { r: 8, pe: 17 };
const load = () => D ||= Promise.all([get('/data/profits.json?t=' + new Date().toLocaleDateString('en-CA')), get('/data/px/universe.json?v=2'), get('/data/px/latest.json?t=' + new Date().toLocaleDateString('en-CA'))]).then(([p, u, l]) => {
  const q = l.q, fx = { GBP: 1, USD: q.GBPUSD.r.at(-1)[1], EUR: q.GBPEUR.r.at(-1)[1] }, U = Object.fromEntries(u.map(x => [x.s, x]));
  return p.rows.filter(r => q[r.s] && U[r.s] && fx[r.c]).map(r => { const [d, v] = q[r.s].r.at(-1), c = q[r.s].c, cap = v / fx[c] * fx[r.c] * r.sh, a = r.y[0], b = r.y.at(-1);
    return { ...r, n: U[r.s].n.replace(/^British Airways owner /, '').replace(/ \(A\)$/, ''), k: U[r.s].k, uk: /\.L$/.test(r.s), p: v, pc: c, d, cap, pe: cap / r.t, past: a > 0 && b > 0 ? (b / a) ** (1 / 3) - 1 : null }; }).sort((a, b) => a.n.localeCompare(b.n));
});
/* Dividends over the last year, as a share of the price. */
const Y = {}, yld = r => Y[r.s] ||= get('/data/px/' + encodeURIComponent(r.s) + '.json?w=' + Math.floor(Date.now() / 6048e5)).then(f => (f.dv || []).reduce((s, [d, a]) => d > r.d - 365 ? s + a : s, 0) / r.p).catch(() => 0);
const need = (r, y, o) => (1 + o.r / 100 - y) * (r.pe / o.pe) ** .2 - 1, worth = (r, y, o, g) => r.p * o.pe / r.pe * ((1 + g) / (1 + o.r / 100 - y)) ** 5;

function chart(el, r, g, h) {
  const W = Math.max(280, el.clientWidth), dup = r.fy === r.at, base = +r.at.slice(0, 4), fy = +r.fy.slice(0, 4), B = r.y.map((v, i) => [fy - 3 + i, v, 'a']); if (dup) B[3][2] = 'n'; else B.push(['12 months', r.t, 'n']);
  for (let i = 1; i <= 5; i++) B.push([base + i, r.t * (1 + g) ** i, 'f']);
  const hi = Math.max(...B.map(b => b[1]), 0), lo = Math.min(...B.map(b => b[1]), 0), T = 26, Z = 26, k = (h - T - Z - (lo < 0 ? 16 : 0)) / (hi - lo), y0 = T + hi * k, s = W / B.length, w = Math.min(54, s * .68), few = W < 600;
  el.innerHTML = `<svg viewBox="0 0 ${W} ${h}" width="${W}" height="${h}" role="img" aria-label="${esc(poss(r.n))} yearly profit, and the profit its share price needs in each of the next five years. It reaches ${bn(B.at(-1)[1], r.c)} by ${base + 5}.">${B.map(([l, v, t], i) => { const x = i * s + (s - w) / 2, H = Math.max(2, Math.abs(v) * k), y = v >= 0 ? y0 - H : y0, show = !few || t === 'n' || i === B.length - 1; return `<rect class="${t}" style="--i:${i}" x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${w.toFixed(1)}" height="${H.toFixed(1)}"/>${show ? `<text class="v" style="--i:${i}" x="${i === B.length - 1 && few ? W : x + w / 2}" y="${v >= 0 ? y - 8 : y + H + 16}" text-anchor="${i === B.length - 1 && few ? 'end' : 'middle'}">${bn(v, r.c)}</text>` : ''}<text x="${x + w / 2}" y="${h - 6}" text-anchor="middle">${few ? (t === 'n' && !dup ? 'Now' : "'" + String(l).slice(2)) : l}</text>`; }).join('')}<path d="M0 ${y0}H${W}"/></svg>`;
}
const opts = (R, on) => ['UK', 'US and Europe'].map((g, i) => `<optgroup label="${g === 'UK' ? 'London listed' : 'Listed in New York'}">${R.filter(r => r.uk === !i).map(r => `<option value="${esc(r.s)}"${r.s === on ? ' selected' : ''}>${esc(r.n)}</option>`).join('')}</optgroup>`).join('');
const head = (r, g) => g >= .005 ? `${esc(poss(r.n))} profit needs to grow <em>${pc(g)} a year</em>` : g > -.005 ? `${esc(poss(r.n))} profit needs to <em>stay where it is</em>` : `${esc(poss(r.n))} profit could fall <em>${pc(-g)} a year</em>`;

async function mount(el, { compact, start = 'NVDA', picks = ['NVDA', 'TSLA', 'AAPL', 'TSCO.L', 'SHEL.L'] } = {}) {
  let R; try { R = await load(); } catch (e) { el.innerHTML = '<p class="pi-e">Company figures did not load. Refresh the page to try again.</p>'; return; }
  let s = R.some(r => r.s === start) ? start : R[0].s, o = { ...DEF }, mine = null; const $ = q => el.querySelector(q);
  el.classList.add('pi'); if (compact) { el.classList.add('cp', 'in'); setTimeout(() => el.classList.remove('in'), 1700); }
  el.innerHTML = `<div class="pi-t"><label for="pi-s${compact ? 'c' : ''}">Company</label><select id="pi-s${compact ? 'c' : ''}">${opts(R, s)}</select><div class="pi-c">${picks.map(p => R.find(r => r.s === p)).filter(Boolean).map(r => `<button type="button" data-s="${esc(r.s)}">${esc(r.n)}</button>`).join('')}</div></div>
<div aria-live="polite"><h2 class="pi-h"></h2><p class="pi-p"></p></div><div class="pi-g"></div><div class="pi-k"><span><i class="a"></i>Past years</span><span><i class="n"></i>Latest year</span><span><i class="f"></i>What the price needs</span></div>
${compact ? '<a class="pi-a" href="/what-the-price-assumes.html">Change the assumptions and see every company</a>' : `<div class="pi-f"></div><div class="pi-2"><div><h3>Your assumptions</h3><label>Return you want each year<b data-v="r"></b><input type="range" data-o="r" min="4" max="15" step="1" value="8"></label><label>Price to earnings in five years<b data-v="pe"></b><input type="range" data-o="pe" min="8" max="40" step="1" value="17"></label><p>8% is roughly what shares have returned over the long run. 17 is close to the long-run average for large US companies.</p></div><div class="pi-m"><h3>Your forecast</h3><label>Profit growth a year<b data-v="g"></b><input type="range" data-o="g" min="-20" max="60" step="1"></label><span>Worth to you today</span><strong></strong><p aria-live="polite"></p></div></div>`}`;
  const draw = async () => { const r = R.find(x => x.s === s), y = await yld(r); if (r.s !== s) return; const g = need(r, y, o), f = r.t * (1 + g) ** 5, yr = +r.at.slice(0, 4) + 5;
    $('select').value = s; el.querySelectorAll('.pi-c button').forEach(b => b.setAttribute('aria-pressed', b.dataset.s === s));
    $('.pi-h').innerHTML = head(r, g); $('.pi-p').textContent = `At ${px(r.p, r.pc)} a share, it has to earn ${bn(f, r.c)} a year by ${yr} to give you ${o.r}% a year. It earned ${bn(r.t, r.c)} in the latest 12 months.`; chart($('.pi-g'), r, g, compact ? 220 : 300);
    if (compact) return;
    $('.pi-f').innerHTML = [['Price', px(r.p, r.pc), new Date(r.d * DAY).toLocaleDateString('en-GB', { day: 'numeric', month: 'long', timeZone: 'UTC' })], ['Price to earnings', num(r.pe, 1), 'on the latest 12 months'], ['Growth needed', pc(g), 'a year for five years'], ['Growth achieved', r.past == null ? 'n/a' : pc(r.past), r.past == null ? 'it made a loss in this period' : `a year, ${+r.fy.slice(0, 4) - 3} to ${r.fy.slice(0, 4)}`], ['Dividend', num(y * 100, 1) + '%', 'of the price, last 12 months']].map(([a, b, c]) => `<div><span>${a}</span><b>${b}</b><small>${c}</small></div>`).join('');
    if (mine == null) { mine = Math.max(-20, Math.min(60, Math.round(g * 100))); $('[data-o=g]').value = mine; }
    $('[data-v=r]').textContent = o.r + '%'; $('[data-v=pe]').textContent = o.pe; $('[data-v=g]').textContent = pc(mine / 100);
    const v = worth(r, y, o, mine / 100), w = v / r.p - 1, ret = (o.pe / r.pe * (1 + mine / 100) ** 5) ** .2 - 1 + y; $('.pi-m strong').textContent = px(v, r.pc); $('.pi-m p').textContent = `${Math.abs(w) < .02 ? 'About the same as' : num(Math.abs(w) * 100, 0) + '% ' + (w > 0 ? 'more' : 'less') + ' than'} the current price. If you were right, buying at ${px(r.p, r.pc)} would return about ${pc(ret)} a year.`; };
  const pick = v => { s = v; mine = null; if (!compact) history.replaceState(null, '', '?c=' + encodeURIComponent(v)); draw(); };
  $('select').onchange = e => pick(e.target.value); el.addEventListener('click', e => { const b = e.target.closest('[data-s]'); if (b) pick(b.dataset.s); });
  el.addEventListener('input', e => { const k = e.target.dataset.o; if (!k) return; if (k === 'g') mine = +e.target.value; else o[k] = +e.target.value; draw(); });
  let w = 0; new ResizeObserver(() => { const n = $('.pi-g').clientWidth; if (n && n !== w) { w = n; draw(); } }).observe(el); draw(); return { pick };
}
async function table(el, onPick) {
  let R; try { R = await load(); } catch (e) { return; } const ys = await Promise.all(R.map(yld)), L = R.map((r, i) => ({ ...r, g: need(r, ys[i], DEF) })); let key = 'g', up = false, mk = 'all', full = false;
  const C = [['n', 'Company'], ['pe', 'Price to earnings'], ['g', 'Growth needed'], ['past', 'Growth achieved']];
  const draw = () => { const v = L.filter(r => mk === 'all' || (mk === 'uk') === r.uk).sort((a, b) => { const x = a[key], y = b[key]; if (x == null) return 1; if (y == null) return -1; return (typeof x === 'string' ? x.localeCompare(y) : x - y) * (up ? 1 : -1); });
    el.innerHTML = `<div class="pi-c" role="group" aria-label="Market">${[['all', 'All'], ['uk', 'London'], ['us', 'New York']].map(([a, b]) => `<button type="button" data-m="${a}" aria-pressed="${a === mk}">${b}</button>`).join('')}</div><div class="scroll"><table class="t pi-l"><thead><tr>${C.map(([k, t]) => `<th scope="col" aria-sort="${k === key ? up ? 'ascending' : 'descending' : 'none'}"><button type="button" data-k="${k}">${t}</button></th>`).join('')}</tr></thead><tbody>${(full ? v : v.slice(0, 15)).map(r => `<tr><td><button type="button" data-s="${esc(r.s)}">${esc(r.n)}</button></td><td>${num(r.pe, 1)}</td><td class="k">${pc(r.g)}</td><td>${r.past == null ? 'n/a' : pc(r.past)}</td></tr>`).join('')}</tbody></table></div>${full || v.length <= 15 ? '' : `<button type="button" class="pi-x" data-x>Show all ${v.length} companies</button>`}`; };
  el.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; const { k, m, s } = b.dataset; if (s) return onPick(s); if ('x' in b.dataset) { full = true; draw(); el.querySelectorAll('.pi-l td button')[15].focus(); return; } if (m) mk = m; if (k) { up = k === key ? !up : k === 'n'; key = k; } draw(); const f = el.querySelector(m ? `[data-m=${m}]` : `[data-k=${k}]`); f && f.focus(); }); draw();
}
window.MBDPriced = { mount, table, load, need, worth };
})();
