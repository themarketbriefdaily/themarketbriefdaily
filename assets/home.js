/* Home page: London view, holdings chart, course routes, price dial and research steps. */
(() => {
if (location.hash === '#game') { location.replace('/market-simulation.html'); return; }
const $ = i => document.getElementById(i), esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const press = (box, n) => [...box.children].forEach((b, i) => b.setAttribute('aria-pressed', i === n));
const pc = (v, d = 1) => (v >= 0 ? '+' : '−') + Math.abs(v).toFixed(d) + '%';
const dt = (n, o) => new Date(n * 864e5).toLocaleDateString('en-GB', { timeZone: 'UTC', ...o });
const lerp = (a, b, q) => a + (b - a) * q;

/* view of London, chosen by the time there */
const SHUT = { L: ['2026-12-25','2026-12-28','2027-01-01','2027-03-26','2027-03-29','2027-05-03','2027-05-31','2027-08-30','2027-12-27','2027-12-28'], N: ['2026-12-25','2027-01-01','2027-01-18','2027-02-15','2027-03-26','2027-05-31','2027-06-18','2027-07-05','2027-09-06','2027-11-25','2027-12-24'] };
function now() {
  const at = z => { const p = Object.fromEntries(new Intl.DateTimeFormat('en-GB', { timeZone: z, weekday: 'short', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).formatToParts(new Date()).map(x => [x.type, x.value])); return { m: +p.hour * 60 + +p.minute, d: p.year + '-' + p.month + '-' + p.day, w: /Sat|Sun/.test(p.weekday), t: p.hour + ':' + p.minute }; };
  const l = at('Europe/London'), n = at('America/New_York'), L = !l.w && !SHUT.L.includes(l.d) && l.m >= 480 && l.m < 990, N = !n.w && !SHUT.N.includes(n.d) && n.m >= 570 && n.m < 960;
  return { v: l.m >= 480 && l.m < 990 ? 0 : l.m >= 990 && l.m < 1260 ? 1 : 2, s: "It's " + l.t + ' in London. ' + (L && N ? 'London and New York are both trading.' : L ? 'The London market is open.' : N ? 'London has closed and New York is trading.' : 'London and New York are both closed.') };
}
const VW = ['day', 'evening', 'night'], hero = $('hero'), pics = { 1: hero.querySelector('.pic') };
function view(v) { if (!pics[v]) { pics[v] = document.createElement('div'); pics[v].className = 'pic ' + VW[v]; hero.prepend(pics[v]); pics[v].offsetWidth; } for (const k in pics) pics[k].classList.toggle('on', +k === v); press($('vws'), v); }
{ const w = now(); view(w.v); $('clock').textContent = w.s; document.querySelector('.vw').hidden = false; setInterval(() => $('clock').textContent = now().s, 3e4); [...$('vws').children].forEach((b, i) => b.onclick = () => view(i)); }

/* course routes */
const CR={ea:['Equity Analysis',10],fa:['Financial Accounting',11],pm:['Portfolio Management',9],dt:['Deals and Transactions',14],rk:['Bank Risk Management',9],dp:['Derivatives Pricing',10],qm:['Quantitative Methods',7],qf:['Quantitative Finance',13],tg:['Probability and Trading Games',6],gm:['Graduate Mathematics for Quants',10]};
const G = [['Choose my own shares',[['ea','Work out what a business is worth.'],['fa','Check that the profit figures can be trusted.'],['pm','Decide how much to hold and what risk you are taking.']]],['Work on deals or in private equity',[['fa','Every deal model starts from the three statements.'],['ea','Learn the valuation methods a deal is argued over.'],['dt','Build buyout, merger and loan models.']]],['Work in fund management',[['ea','Value a company and defend the number.'],['fa','Find what the accounts leave out.'],['pm','Combine ideas, control risk and measure performance.'],['qm','Test whether a result is real.']]],['Work in bank risk or treasury',[['qm','Learn the statistics behind every risk model.'],['rk','Credit, market, interest rate and liquidity risk.'],['dp','Price the swaps and options banks use to hedge.']]],['Prepare for trading interviews',[['tg','Expected value, making markets and quick estimates.'],['qm','Tell skill from luck in data.'],['qf','Price options and test strategies in Python.']]],['Become a quant researcher',[['qm','Regression, testing and model accuracy.'],['dp','The contracts, and how each is priced.'],['qf','Pricing, portfolios and strategies, with code.'],['tg','Practise the problems that interviews use.'],['gm','The theory underneath, with proofs.']]]];
const IDS = ['invest', 'deals', 'funds', 'risk', 'trading', 'quant'];
$('goals').innerHTML = G.map((g, i) => `<button type="button" aria-pressed="${!i}">${g[0]}</button>`).join('');
function route(g) {
  const R = G[g][1], N = R.length, off = q => [0, 46, 14, 58, 26][q % 5], xs = R.map((z, q) => [q / N * 1000 + 23, 26 + off(q)]);
  let w = 'M' + xs[0].map(v => v.toFixed(1)).join(' '); for (let q = 1; q < N; q++) { const u = xs[q - 1], v = xs[q], m = (u[0] + v[0]) / 2; w += 'C' + [m, u[1] + (q % 2 ? -26 : 26), m, v[1] + (q % 2 ? 26 : -26), v[0], v[1]].map(x => x.toFixed(1)).join(' '); }
  $('route').innerHTML = `<svg class="wave" viewBox="0 0 1000 120" preserveAspectRatio="none" aria-hidden="true"><path d="${w}" fill="none" stroke="#0B1638" stroke-width="3" stroke-dasharray="1 9" stroke-linecap="round" vector-effect="non-scaling-stroke"/></svg>` + R.map(([c, t], q) => `<div class="stop" style="--o:${off(q)}px"><span aria-hidden="true">${q + 1}</span><div><b>${CR[c][0]}</b><p>${CR[c][1]} weeks</p><p>${t}</p></div></div>`).join('');
  press($('goals'), g); $('rt').href = '/course.html#route-' + IDS[g];
}
[...$('goals').children].forEach((b, i) => b.onclick = () => route(i)); route(0);

/* research steps */
const ST = [['The economy','The Fed was raising rates and its balance sheet was flat. In those conditions I look for companies that are growing and profitable without much debt.'],['The industry','Nvidia makes the chips most AI companies need. Its estimated share of sales is about 75%, down from around 87% in 2024, so rivals are catching up.'],['The company','Revenue in the quarter to October was $115.8bn, up 103% on a year earlier. The chief executive had resigned and been reinstated, and I thought demand for the chips was unharmed.'],['The accounts','The filing had warnings. Three customers made up 36% of revenue, Nvidia had agreed to buy $390bn of supply and capacity, and three US authorities were investigating.'],['What the price assumes','At the $130.29 I paid, profit has to grow about 3% a year for five years to return 8% a year. That looks low for a company growing this fast.'],['What would prove me wrong','I write down what would make me sell. For Nvidia I would reconsider if past results were restated, margins missed the forecast, or big customers cut their spending plans.']];
$('steps').innerHTML = ST.map((s, i) => `<button type="button" role="tab" id="st${i}" aria-controls="sp${i}"><span>${i + 1}</span>${s[0]}</button>`).join('');
$('stepp').innerHTML = ST.map((s, i) => `<p role="tabpanel" id="sp${i}" aria-labelledby="st${i}">${s[1]}</p>`).join('');
{ const T = [...$('steps').children], go = (i, f) => { T.forEach((b, k) => { b.setAttribute('aria-selected', k === i); b.tabIndex = k === i ? 0 : -1; $('sp' + k).hidden = k !== i; }); if (f) T[i].focus(); };
  T.forEach((b, i) => { b.onclick = () => go(i); b.onkeydown = e => { const d = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key]; if (d) { e.preventDefault(); go((i + d + 6) % 6, 1); } else if (e.key === 'Home' || e.key === 'End') { e.preventDefault(); go(e.key === 'Home' ? 0 : 5, 1); } }; }); go(0); }

/* holdings chart */
function plot(a, span) {
  const T0 = a.lots[0], end = a.t[a.t.length - 1], from = span === 0 ? T0 - Math.max(12, (end - T0) * 0.12) : end - 365 * span;
  const I = a.t.map((t, i) => i).filter(i => a.t[i] >= from), n = I.length, t0 = a.t[I[0]];
  const all = I.flatMap(i => [a.p[i], a.s[i]]).concat(0), hi0 = Math.max(...all), lo0 = Math.min(...all), st = [1, 2, 5, 10, 20, 25, 50, 100, 200].find(s => (hi0 - lo0) / s <= 6) || 400;
  const hi = Math.ceil(hi0 / st + 0.15) * st, lo = Math.floor(lo0 / st - 0.15) * st, X = t => (t - t0) / (end - t0) * 1000, Y = v => (hi - v) / (hi - lo) * 400, f = v => v.toFixed(1);
  const pt = (i, s) => f(X(a.t[i])) + ' ' + f(Y(a[s][i])), line = (l, s) => l.length ? 'M' + l.map(i => pt(i, s)).join('L') : 'M0 0';
  const post = I.filter(i => a.t[i] >= T0), pre = I.filter(i => a.t[i] <= T0); let up = 'M0 0', dn = 'M0 0';
  for (let q = 1; q < post.length; q++) { const i = post[q - 1], j = post[q], g = a.p[i] - a.s[i], h = a.p[j] - a.s[j], quad = (x1, p1, s1, x2, p2, s2) => 'M' + f(x1) + ' ' + f(Y(p1)) + 'L' + f(x2) + ' ' + f(Y(p2)) + 'L' + f(x2) + ' ' + f(Y(s2)) + 'L' + f(x1) + ' ' + f(Y(s1)) + 'Z';
    if (g * h >= 0) { const z = quad(X(a.t[i]), a.p[i], a.s[i], X(a.t[j]), a.p[j], a.s[j]); if (g + h >= 0) up += z; else dn += z; }
    else { const w = g / (g - h), x = lerp(X(a.t[i]), X(a.t[j]), w), v = lerp(a.p[i], a.p[j], w), z1 = quad(X(a.t[i]), a.p[i], a.s[i], x, v, v), z2 = quad(x, v, v, X(a.t[j]), a.p[j], a.s[j]); if (g > 0) { up += z1; dn += z2; } else { dn += z1; up += z2; } } }
  let grid = ''; const yl = []; for (let v = lo; v <= hi + 0.01; v += st) { grid += 'M0 ' + f(Y(v)) + 'H1000'; yl.push({ p: Y(v) / 4, t: (v < 0 ? '−' : v > 0 ? '+' : '') + Math.abs(v) + '%' }); }
  const xl = [0.06, 0.35, 0.65, 0.94].map(q => ({ p: q * 100, t: dt(Math.round(lerp(t0, end, q)), end - t0 > 500 ? { month: 'short', year: 'numeric' } : { day: 'numeric', month: 'short' }) }));
  const near = t => I.reduce((b, i) => Math.abs(a.t[i] - t) < Math.abs(a.t[b] - t) ? i : b, I[0]);
  return { a, I, X, Y, yl, xl, near, t0, end, c: { grid, up, dn, zero: 'M0 ' + f(Y(0)) + 'H1000', sp: line(I, 's'), pre: line(pre, 'p'), line: line(post, 'p') }, lots: a.lots.map(t => { const i = near(t); return { x: X(a.t[i]) / 10, y: Y(a.p[i]) / 4 }; }) };
}
function holdings(H) {
  H.forEach(a => { let t = a.d0; a.t = [t].concat(a.d.map(x => t += x)); });
  const box = $('hc'); let n = 0, r = 0, D, L;
  box.innerHTML = `<h2 class="vh">Shares I've bought</h2><div class="ht"><div class="pl" role="group" aria-label="Choose a holding">${H.map(h => `<button type="button">${esc(h.n)} ${pc(h.ret)}</button>`).join('')}</div><div class="pl s" role="group" aria-label="Choose a period"><button type="button">Since I bought</button><button type="button">1 year</button><button type="button">3 years</button></div></div><div class="rd"><b class="R"></b><span></span></div><div class="pt"></div><div class="lg"></div><p class="why"></p><p class="nt"></p>`;
  const q = s => box.querySelector(s), P = q('.pt'), [hs, ps] = box.querySelectorAll('.pl');
  const read = i => { const a = D.a, x = D.X(a.t[i]) / 10; q('.R').textContent = pc(a.p[i]); q('.rd span').innerHTML = `<b>${a.c}${(a.pr * (1 + a.p[i] / 100)).toFixed(2)}</b> on ${dt(a.t[i], { day: 'numeric', month: 'long', year: 'numeric' })}<br>S&amp;P 500${a.c === '£' ? ' in pounds' : ''} ${pc(a.s[i])}`;
    P.querySelector('.d1').style.cssText = `left:${x}%;top:${D.Y(a.p[i]) / 4}%`; P.querySelector('.d2').style.cssText = `left:${x}%;top:${D.Y(a.s[i]) / 4}%`; P.querySelector('.hr').setAttribute('d', i === L ? 'M0 0' : `M${x * 10} 0V400`); };
  const draw = () => {
    const a = H[n], b0 = (D = plot(a, [0, 1, 3][r])).lots[0], c = D.c, S = 'S&amp;P 500' + (a.c === '£' ? ' in pounds' : ''); L = D.I[D.I.length - 1]; press(hs, n); press(ps, r);
    P.innerHTML = `<svg viewBox="0 0 1000 400" preserveAspectRatio="none" role="img" aria-label="${esc(a.n)} has returned ${pc(a.ret)} since I bought it, against ${pc(a.s[L])} for the S&amp;P 500"><path d="${c.grid}" stroke="#E6ECF7"/><path d="${c.up}" style="fill:#2347F0;opacity:.14"/><path d="${c.dn}" style="fill:#E4472E;opacity:.18"/><path d="${c.zero}" stroke="#4C5878" stroke-dasharray="3 5"/><path d="${c.sp}" stroke="#8494B4" stroke-width="2"/><path d="${c.pre}" stroke="#2347F0" opacity=".45" stroke-width="2.2"/><path d="${c.line}" stroke="#2347F0" stroke-width="3"/><path class="hr" d="M0 0" stroke="#0B1638"/></svg>`
      + D.yl.map(y => `<span class="y" style="top:${y.p}%">${y.t}</span>`).join('') + D.xl.map(x => `<span class="x" style="left:${x.p}%">${x.t}</span>`).join('') + D.lots.map(l => `<i class="lot" style="left:${l.x}%;top:${l.y}%"></i>`).join('')
      + `<span class="buy" style="left:${b0.x}%;top:${b0.y}%;transform:translate(${b0.x > 70 ? -92 : -12}%,${b0.y > 80 ? -50 : 18}px)">Bought ${dt(a.lots[0], { day: 'numeric', month: 'short' })}${a.lots.length > 1 ? ', ' + a.lots.length + ' purchases' : ''}</span><i class="d2"></i><i class="d1"></i>`;
    q('.lg').innerHTML = `<span><i style="--c:#2347F0"></i>${esc(a.n)}</span><span><i style="--c:#8494B4"></i>${S}</span><span>0% is the average price I paid. Shading shows the gap between the two since I bought.</span>`;
    q('.why').innerHTML = `${esc(a.w)} <a href="${esc(a.u)}">Read the full reasoning</a>`; q('.nt').textContent = `Prices to ${dt(a.t[L], { day: 'numeric', month: 'long', year: 'numeric' })}, before fees and currency. Past returns are not a guide to future ones.`; read(L);
  };
  [...hs.children].forEach((b, i) => b.onclick = () => { n = i; draw(); }); [...ps.children].forEach((b, i) => b.onclick = () => { r = i; draw(); });
  P.onpointermove = e => { const k = P.getBoundingClientRect(), w = Math.max(0, Math.min(1, (e.clientX - k.left) / k.width)); read(D.near(D.t0 + w * (D.end - D.t0))); }; P.onpointerleave = () => read(L);
  draw();
}

/* what the price assumes */
function dial(F) {
  const cl = g => Math.max(-20, Math.min(40, g)), ang = g => Math.PI * (1 - (cl(g) + 20) / 60), pol = (g, r) => (220 + r * Math.cos(ang(g))).toFixed(1) + ' ' + (215 - r * Math.sin(ang(g))).toFixed(1), lane = {};
  const dots = F.slice().sort((a, b) => a[2] - b[2]).map(x => { const b = Math.round((cl(x[2]) + 20) / 2.2), q = lane[b] = (lane[b] || 0) + 1; return 'M' + pol(x[2], 180 + [0, 9, -9, 18, -18, 25, -25][(q - 1) % 7]) + 'h0.01'; }).join('');
  $('dial').innerHTML = `<div class="dl"><svg viewBox="0 -22 440 262" role="img" aria-label="Yearly profit growth needed by ${F.length} companies"><path d="M40 215A180 180 0 0 1 400 215" fill="none" stroke="#DCE6FF" stroke-width="58"/><path d="${dots}" fill="none" stroke="#7F9CDD" stroke-width="7.5" stroke-linecap="round"/><path id="dd" stroke="#E4472E" stroke-width="19" stroke-linecap="round"/><g fill="currentColor" font-size="14"><text x="4" y="236">−20% or less</text><text x="220" y="-6" text-anchor="middle">10%</text><text x="436" y="236" text-anchor="end">40% or more</text></g></svg><p class="n" aria-live="polite"><b></b>a year needed</p></div><label>Company<select>${F.map(f => `<option value="${esc(f[0])}"${f[0] === 'NVDA' ? ' selected' : ''}>${esc(f[1])}</option>`).join('')}</select></label><p class="sy"></p>`;
  const s = $('dial').querySelector('select'), go = () => { const f = F.find(x => x[0] === s.value), g = Math.round(f[2]); $('dd').setAttribute('d', 'M' + pol(f[2], 180) + 'h0.01'); $('dial').querySelector('.n b').textContent = (g < 0 ? '−' : '') + Math.abs(g) + '%'; $('dial').querySelector('.sy').textContent = f[3] == null ? f[1] + ' made a loss in one of the years compared, so past growth is not shown.' : f[1] + (/s$/.test(f[1]) ? "' profit " : "'s profit ") + (f[3] >= 0 ? 'grew ' : 'fell ') + Math.abs(f[3]).toFixed(0) + '% a year over the past three years.'; };
  s.onchange = go; go();
}

fetch('/data/home.json', { cache: 'no-cache' }).then(r => { if (!r.ok) throw 0; return r.json(); }).then(d => {
  holdings(d.h); dial(d.f); for (const k of ['fed', 'track', 'v5c']) $(k).innerHTML = d[k]; $('fedt').textContent = d.fedt; $('trackt').textContent = d.trackt;
  $('qt').innerHTML = d.q.map(([n, v, c]) => `<span>${esc(n)} <b>${esc(v)}</b> <span class="${c >= 0 ? 'u' : 'w'}">${pc(c)}</span></span>`).join('');
}).catch(e => { console.warn('home data', e); $('dial').innerHTML = '<p>Company figures did not load. Refresh the page to try again.</p>'; });
})();
