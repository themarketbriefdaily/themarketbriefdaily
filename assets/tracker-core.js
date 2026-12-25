/* Portfolio tracker calculations. No page code here, so the same file runs in the browser and in the tests. */
(function (root) {
'use strict';
const DAY = 864e5, toDay = s => Math.round(Date.parse(s + 'T00:00:00Z') / DAY), iso = d => new Date(d * DAY).toISOString().slice(0, 10);
const sum = a => a.reduce((x, y) => x + y, 0), mean = a => sum(a) / a.length;
const cov = (a, b) => { const p = mean(a), q = mean(b); let s = 0; for (let i = 0; i < a.length; i++) s += (a[i] - p) * (b[i] - q); return s / (a.length - 1); };

/* A price file plus the newest closes becomes one series. */
function series(file, latest) {
  const days = [], px = [];
  if (file) { let d = file.d0; days.push(d); for (const g of file.d) days.push(d += g); px.push(...file.p); }
  for (const [d, p] of (latest && latest.r) || []) { const i = days.lastIndexOf(d); if (i >= 0) px[i] = p; else if (!days.length || d > days[days.length - 1]) { days.push(d); px.push(p); } }
  return { c: (file && file.c) || (latest && latest.c) || 'GBP', days, px, sp: (file && file.sp) || [], dv: (file && file.dv) || [] };
}
/* Last known price on or before a day. */
function at(s, day) { let lo = 0, hi = s.days.length - 1, r = -1; while (lo <= hi) { const m = (lo + hi) >> 1; if (s.days[m] <= day) { r = m; lo = m + 1; } else hi = m - 1; } return r < 0 ? null : s.px[r]; }

/* fx: {USD: series of dollars per pound, EUR: ...}. Returns pounds per unit of the currency. */
const rate = (fx, c, day) => { if (c === 'GBP') return 1; const s = fx[c]; if (!s || !s.days.length) return null; return 1 / (at(s, day) ?? s.px[0]); };
const splitFactor = (s, day) => s.sp.reduce((f, [d, r]) => d > day ? f * r : f, 1);

/* Annual rate that makes the flows and the final value balance. flows: [[day, amount]], money in is negative. */
function xirr(flows, end, endDay) {
  const f = flows.concat([[endDay, end]]), d0 = f[0][0], npv = r => sum(f.map(([d, a]) => a / Math.pow(1 + r, (d - d0) / 365)));
  if (!f.some(x => x[1] > 0) || !f.some(x => x[1] < 0) || endDay <= d0) return null;
  let lo = -0.9999, hi = 1; while (npv(hi) > 0 && hi < 1e7) hi *= 4;
  if (npv(lo) < 0 || npv(hi) > 0) return null;
  for (let i = 0; i < 200; i++) { const m = (lo + hi) / 2; npv(m) > 0 ? lo = m : hi = m; }
  return (lo + hi) / 2;
}

/* trades: {s, d:'YYYY-MM-DD', k:'buy'|'sell'|'div', q, p, f fees in pounds, tot pounds}. S: symbol -> series. */
function run(trades, S, fx, bench) {
  const T = trades.filter(t => S[t.s]).map((t, i) => {
    const s = S[t.s], day = toDay(t.d), r = rate(fx, t.c || s.c, day) ?? 1, gross = t.tot != null ? +t.tot : t.k === 'div' ? 0 : t.q * t.p * r + (t.k === 'buy' ? 1 : -1) * (+t.f || 0);
    return { ...t, i, day, amt: Math.max(0, gross), Q: t.k === 'div' ? 0 : t.q * splitFactor(s, day) };
  }).sort((a, b) => a.day - b.day || (a.k === 'buy' ? 0 : 1) - (b.k === 'buy' ? 0 : 1) || a.i - b.i);
  if (!T.length) return null;
  const syms = [...new Set(T.map(t => t.s))], first = T[0].day, own = new Set(T.filter(t => t.k === 'div').map(t => t.s));
  const D = new Set(T.map(t => t.day)); for (const s of syms) for (const d of S[s].days) if (d >= first) D.add(d);
  if (bench) for (const d of bench.days) if (d >= first) D.add(d);
  const top = Math.max(...D); for (const x of [...syms.map(s => S[s]), bench]) for (const [d] of (x ? x.dv : [])) if (d >= first && d <= top) D.add(d); /* dividends can fall on a day without a price */
  const days = [...D].sort((a, b) => a - b), last = days[days.length - 1];
  const pos = {}; for (const s of syms) pos[s] = { s, q: 0, cost: 0, real: 0, div: 0, inn: 0, out: 0, flows: [], first: null, warn: false };
  const div = {}; for (const s of syms) if (!own.has(s)) for (const [d, a] of S[s].dv) if (d >= first && d <= last) (div[d] = div[d] || []).push([s, a]);
  const cols = { days, v: [], idx: [], bv: [], bidx: [], paid: [] }, flows = [], bflows = []; let ti = 0, prev = 0, idx = 1, units = 0, paid = 0, bidx = 1, bprev = null, bout = 0;
  const bdv = bench ? new Map(bench.dv) : new Map(), book = (o, d, a) => { const l = o[o.length - 1]; l && l[0] === d ? l[1] += a : o.push([d, a]); };
  const bpx = d => { const p = at(bench, d); return p == null ? null : p * rate(fx, bench.c, d); };
  for (const d of days) {
    let C = 0, W = 0;
    for (const [s, a] of (div[d] || [])) { const p = pos[s]; if (p.q > 1e-9) { const g = p.q * a * rate(fx, S[s].c, d); p.div += g; p.out += g; W += g; p.flows.push([d, g]); } }
    for (; ti < T.length && T[ti].day === d; ti++) {
      const t = T[ti], p = pos[t.s];
      if (t.k === 'buy') { p.q += t.Q; p.cost += t.amt; p.inn += t.amt; C += t.amt; p.first = p.first ?? d; p.flows.push([d, -t.amt]); }
      else if (t.k === 'sell') { const q = Math.min(t.Q, p.q); if (t.Q > p.q * 1.0005 + 1e-6) p.warn = true; const a = t.Q > 0 ? t.amt * q / t.Q : 0, c = p.q > 0 ? p.cost * q / p.q : 0; p.q -= q; p.cost -= c; p.real += a - c; p.out += a; W += a; p.flows.push([d, a]); if (p.q < 1e-9) { p.q = 0; p.cost = 0; } }
      else { p.div += t.amt; p.out += t.amt; W += t.amt; p.flows.push([d, t.amt]); }
    }
    let V = 0; for (const s of syms) { const p = pos[s]; if (p.q) V += p.q * (at(S[s], d) ?? S[s].px[0]) * rate(fx, S[s].c, d); }
    if (prev + C > 1e-9) idx *= (V + W) / (prev + C);
    paid += C - W; if (C) book(flows, d, -C); if (W) book(flows, d, W);
    if (bench) {
      const b = bpx(d); if (b != null) {
        const g = bdv.has(d) ? 1 + bdv.get(d) / at(bench, d) : 1; units *= g; if (bprev) bidx *= b * g / bprev; bprev = b;
        units += C / b; if (C) book(bflows, d, -C); if (W && V + W > 0) { const out = units * b * W / (V + W); units -= out / b; bout += out; book(bflows, d, out); }
        cols.bv.push(units * b);
      } else cols.bv.push(null);
      cols.bidx.push(bidx);
    }
    cols.v.push(V); cols.idx.push(idx); cols.paid.push(paid); prev = V;
  }
  const rows = syms.map(s => { const p = pos[s], S1 = S[s], px = at(S1, last) ?? 0, val = p.q * px * rate(fx, S1.c, last), i = S1.days.length - 1, before = i > 0 ? S1.px[i - 1] : px; return { ...p, px, c: S1.c, val, gain: val + p.out - p.inn, ret: p.inn ? (val + p.out - p.inn) / p.inn : null, avg: p.q ? p.cost / p.q : null, irr: xirr(p.flows, val, last), day: before ? S1.px[i] / before - 1 : 0, pday: S1.days[i] }; });
  const val = prev, inn = sum(rows.map(r => r.inn)), out = sum(rows.map(r => r.out)); for (const r of rows) r.w = val ? r.val / val : 0;
  const span = last - first, mwr = xirr(flows, val, last), bend = bench ? cols.bv[cols.bv.length - 1] : null, bm = bench ? xirr(bflows, bend, last) : null;
  let peak = 0, dd = 0; const dds = cols.idx.map(x => { peak = Math.max(peak, x); const q = x / peak - 1; dd = Math.min(dd, q); return q; });
  const annual = r => r == null ? null : span < 365 ? Math.pow(1 + r, span / 365) - 1 : r;
  return { cols, dds, dd, rows, val, inn, out, gain: val + out - inn, div: sum(rows.map(r => r.div)), twr: idx - 1, twrA: span >= 365 ? Math.pow(idx, 365 / span) - 1 : null, mwr: annual(mwr), span, first, last,
    bench: bench ? { val: bend, out: bout, mwr: annual(bm), twr: bidx - 1, gain: bend + sum(bflows.map(f => f[1])) } : null };
}

/* Risk of today's mix, using weekly returns in pounds over up to three years. */
function risk(rows, S, fx, bench, last, weeks = 156) {
  const H = rows.filter(r => r.val > 0), tot = sum(H.map(r => r.val)), fri = []; let d = last; while (((d % 7) + 7) % 7 !== 1) d--; /* day 1 since 1970 was a Friday */
  for (let i = weeks; i >= 0; i--) fri.push(d - 7 * i);
  const path = s => fri.map(x => x < s.days[0] ? null : at(s, x) * rate(fx, s.c, x)), rets = p => p.slice(1).map((v, i) => v == null || p[i] == null ? null : v / p[i] - 1);
  const R = H.map(h => ({ s: h.s, w: h.val / tot, r: rets(path(S[h.s])) })), use = R.filter(x => x.r.filter(v => v != null).length >= 52); if (!use.length) return null;
  const n = Math.min(...use.map(x => x.r.filter(v => v != null).length)), cw = sum(use.map(x => x.w)); for (const x of use) { x.r = x.r.slice(-n); x.u = x.w / cw; }
  const P = Array.from({ length: n }, (_, i) => sum(use.map(x => x.u * x.r[i]))), vp = cov(P, P), ann = Math.sqrt(52);
  const b = bench ? rets(path(bench)).slice(-n) : null, okb = b && b.every(v => v != null);
  let lv = 1, pk = 1, mdd = 0; for (const r of P) { lv *= 1 + r; pk = Math.max(pk, lv); mdd = Math.min(mdd, lv / pk - 1); }
  const so = [...P].sort((x, y) => x - y), k = Math.max(1, Math.round(n * .05)), sd = use.map(x => Math.sqrt(cov(x.r, x.r)));
  return { n, cover: cw, vol: Math.sqrt(vp) * ann, bvol: okb ? Math.sqrt(cov(b, b)) * ann : null, beta: okb ? cov(P, b) / cov(b, b) : null, worst: so[0], bad: mean(so.slice(0, k)), mdd,
    parts: use.map((x, i) => ({ s: x.s, w: x.w, vol: sd[i] * ann, share: vp ? x.u * cov(x.r, P) / vp : 0 })), corr: use.map((x, i) => use.map((y, j) => i === j ? 1 : cov(x.r, y.r) / (sd[i] * sd[j] || 1))), div: vp ? sum(use.map((x, i) => x.u * sd[i])) / Math.sqrt(vp) : 1, eff: 1 / sum(H.map(h => (h.val / tot) ** 2)) };
}
/* Return of today's mix through a past period, for the holdings that existed then. */
function stress(rows, S, fx, a, b) {
  let r = 0, w = 0; const tot = sum(rows.map(x => x.val)), A = toDay(a), B = toDay(b);
  for (const h of rows) { const s = S[h.s]; if (!h.val || s.days[0] > A) continue; r += h.val / tot * (at(s, B) * rate(fx, s.c, B) / (at(s, A) * rate(fx, s.c, A)) - 1); w += h.val / tot; }
  return { ret: w ? r / w : null, cover: w };
}
/* vals: {s: pounds}, target: {s: percent}. Without selling, new money goes to whatever is furthest below target. */
function plan(vals, target, cash, sell) {
  const ks = Object.keys(target).filter(k => target[k] > 0 || vals[k] > 0), t = sum(ks.map(k => +target[k] || 0)), base = sum(ks.map(k => vals[k] || 0)) + cash; if (!t) return [];
  const want = {}; for (const k of ks) want[k] = (+target[k] || 0) / t * base;
  const gap = Object.fromEntries(ks.map(k => [k, want[k] - (vals[k] || 0)])); let mv = gap;
  if (!sell) { const need = sum(ks.map(k => Math.max(0, gap[k]))); mv = Object.fromEntries(ks.map(k => [k, need > 0 ? Math.max(0, gap[k]) * Math.min(1, cash / need) : 0])); }
  return ks.map(k => ({ s: k, now: (vals[k] || 0), move: mv[k], after: base ? ((vals[k] || 0) + mv[k]) / base : 0, target: (+target[k] || 0) / t }));
}

function csv(txt) {
  const out = []; let row = [], cell = '', q = false; txt = txt.replace(/^\uFEFF/, '');
  const sep = (txt.split('\n')[0].match(/;/g) || []).length > (txt.split('\n')[0].match(/,/g) || []).length ? ';' : ',';
  for (let i = 0; i < txt.length; i++) { const c = txt[i]; if (q) { if (c === '"') { if (txt[i + 1] === '"') { cell += '"'; i++; } else q = false; } else cell += c; } else if (c === '"') q = true; else if (c === sep) { row.push(cell); cell = ''; } else if (c === '\n' || c === '\r') { if (c === '\r' && txt[i + 1] === '\n') i++; row.push(cell); if (row.some(x => x.trim())) out.push(row); row = []; cell = ''; } else cell += c; }
  row.push(cell); if (row.some(x => x.trim())) out.push(row); return out;
}
const num = x => { const v = parseFloat(String(x ?? '').replace(/[£$€,\s]/g, '')); return isFinite(v) ? v : null; };
const date = x => { x = String(x || '').trim(); let m = x.match(/^(\d{4})-(\d\d)-(\d\d)/); if (m) return m[0]; m = x.match(/^(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})/); if (m && +m[2] <= 12) return `${m[3]}-${m[2].padStart(2, '0')}-${m[1].padStart(2, '0')}`; return null; };
/* Finds the supported investment behind a broker's ticker. */
function match(tk, cur, uni) {
  tk = String(tk || '').trim().toUpperCase(); if (!tk) return null; const has = s => uni.some(u => u.s === s) ? s : null, us = has(tk.replace('.', '-')), uk = has(tk.endsWith('.L') ? tk : tk.replace(/\.$/, '').replace('.', '-') + '.L');
  return tk.endsWith('.L') ? uk : /GB/i.test(cur || '') ? uk || us : /USD/i.test(cur || '') ? us || uk : us || uk;
}
/* Reads a Trading 212 export or a simple file with date, ticker, type, shares, price, fees. */
function read(txt, uni) {
  const R = csv(txt); if (R.length < 2) return { trades: [], skipped: [], kind: null }; const h = R[0].map(x => x.trim().toLowerCase()), col = (...n) => h.findIndex(x => n.some(y => typeof y === 'string' ? x === y : y.test(x)));
  const t212 = col('action') >= 0 && col('time') >= 0 && col('no. of shares') >= 0;
  const C = t212 ? { a: col('action'), d: col('time'), t: col('ticker'), n: col('name'), q: col('no. of shares'), p: col('price / share'), c: col('currency (price / share)'), tot: col('total', 'total (gbp)'), tc: col('currency (total)'), id: col('id') }
    : { a: col('type', 'action', 'side', 'transaction'), d: col('date', 'trade date', 'time'), t: col('ticker', 'symbol'), n: col('name'), q: col('shares', 'quantity', 'units'), p: col('price', 'price per share'), c: col('currency'), f: col('fees', 'fee', 'charges'), tot: col('total'), tc: -1, id: col('id') };
  if (C.d < 0 || C.t < 0 || C.a < 0) return { trades: [], skipped: [], kind: null }; const trades = [], skipped = [], g = (r, k) => C[k] >= 0 ? r[C[k]] : undefined;
  R.slice(1).forEach((r, i) => {
    const a = String(g(r, 'a') || '').toLowerCase(), k = /dividend/.test(a) || a === 'div' ? 'div' : /buy|bought|purchase/.test(a) ? 'buy' : /sell|sold|sale/.test(a) ? 'sell' : null, d = date(g(r, 'd')), tk = String(g(r, 't') || '').trim();
    if (!k) { if (tk) skipped.push([i + 2, a || 'no type', 'not a buy, sell or dividend']); return; } let q = num(g(r, 'q')), p = num(g(r, 'p')), c = String(g(r, 'c') || '').trim(), tot = num(g(r, 'tot')); const tc = String(g(r, 'tc') || 'GBP').toUpperCase();
    if (c === 'GBX' || c === 'GBp' || /^gbx$/i.test(c)) { p = p == null ? p : p / 100; c = 'GBP'; } c = c.toUpperCase(); if (tc === 'GBX') tot = tot == null ? tot : tot / 100; else if (tc !== 'GBP') tot = null;
    if (!d) return skipped.push([i + 2, tk, 'the date could not be read']); if (!tk) return skipped.push([i + 2, a, 'no ticker']); if (k !== 'div' && !(q > 0)) return skipped.push([i + 2, tk, 'no number of shares']); if (k !== 'div' && !(p > 0) && !(tot > 0)) return skipped.push([i + 2, tk, 'no price']); if (k === 'div' && !(Math.abs(tot) > 0)) return skipped.push([i + 2, tk, 'no dividend amount in pounds']);
    const s = match(tk, c, uni); trades.push({ s: s || 'X:' + tk.toUpperCase(), n: s ? undefined : String(g(r, 'n') || tk).trim(), d, k, q: k === 'div' ? 0 : q, p: p ?? undefined, c: c || undefined, f: num(g(r, 'f')) || undefined, tot: tot == null ? undefined : Math.abs(tot), id: g(r, 'id') || undefined });
  });
  return { trades, skipped, kind: t212 ? 'Trading 212' : 'spreadsheet' };
}
const same = (a, b) => a.id && b.id ? a.id === b.id : a.s === b.s && a.d === b.d && a.k === b.k && Math.abs((a.q || 0) - (b.q || 0)) < 1e-6 && (a.tot != null && b.tot != null && Math.abs(a.tot - b.tot) < .006 || a.p != null && b.p != null && Math.abs(a.p - b.p) < 5e-5 * Math.max(1, a.p));
const api = { toDay, iso, series, at, rate, xirr, run, risk, stress, plan, csv, read, match, same, sum };
if (typeof module !== 'undefined') module.exports = api; else root.TC = api;
})(this);
