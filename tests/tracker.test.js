/* Run with: node tests/tracker.test.js */
const T = require('../assets/tracker-core.js'), A = require('assert'), U = require('../data/px/universe.json');
const near = (a, b, e = 1e-6) => A(Math.abs(a - b) < e, `${a} is not ${b}`), flat = (d0, px, x = {}) => ({ c: 'GBP', days: px.map((_, i) => d0 + i), px, sp: [], dv: [], ...x });
const d0 = T.toDay('2025-01-01');
// doubling in a year is 100% a year
near(T.xirr([[0, -100]], 200, 365), 1); A.equal(T.xirr([[0, -100]], 0, 0), null);
// a purchase, a split and a part sale
{ const s = flat(d0, [10, 10, 11, 12], { sp: [[d0 + 2, 2]] }), o = T.run([{ s: 'A', d: '2025-01-01', k: 'buy', q: 5, p: 20 }, { s: 'A', d: '2025-01-04', k: 'sell', q: 4, p: 12 }], { A: s }, {}, null), r = o.rows[0];
  near(r.q, 6); near(r.cost, 60); near(r.real, 48 - 40); near(o.val, 72); near(o.twr, .2); near(o.gain, 20); }
// dividends count once, and imported dividends replace the automatic ones
{ const s = flat(d0, [10, 10, 10], { dv: [[d0 + 1, 1]] }), b = { s: 'A', d: '2025-01-01', k: 'buy', q: 10, p: 10 }; near(T.run([b], { A: s }, {}, null).div, 10); near(T.run([b, { s: 'A', d: '2025-01-03', k: 'div', q: 0, tot: 8 }], { A: s }, {}, null).div, 8); }
// everything sold, then bought again
{ const o = T.run([{ s: 'A', d: '2025-01-01', k: 'buy', q: 1, p: 10 }, { s: 'A', d: '2025-01-02', k: 'sell', q: 1, p: 11 }, { s: 'A', d: '2025-01-04', k: 'buy', q: 1, p: 20 }], { A: flat(d0, [10, 11, 15, 20, 22]) }, {}, null); near(o.twr, 1.1 * 1.1 - 1); near(o.gain, 3); }
// selling more than you own is capped and flagged
{ const r = T.run([{ s: 'A', d: '2025-01-01', k: 'buy', q: 1, p: 10 }, { s: 'A', d: '2025-01-02', k: 'sell', q: 3, p: 10 }], { A: flat(d0, [10, 10]) }, {}, null).rows[0]; near(r.q, 0); A(r.warn); near(r.real, 0); }
// new money goes to what is furthest below target
{ const p = T.plan({ A: 900, B: 100 }, { A: 50, B: 50 }, 200, false); near(p[0].move, 0); near(p[1].move, 200); const q = T.plan({ A: 900, B: 100 }, { A: 50, B: 50 }, 0, true); near(q[0].move, -400); near(q[1].move, 400); }
// broker tickers
A.equal(T.match('VWRP', 'GBP', U), 'VWRP.L'); A.equal(T.match('BRK.B', 'USD', U), 'BRK-B'); A.equal(T.match('BA', 'GBX', U), 'BA.L'); A.equal(T.match('BA', 'USD', U), 'BA'); A.equal(T.match('IWDA', 'USD', U), 'IWDA.L'); A.equal(T.match('ABCD', 'USD', U), null);
// Trading 212 export: pence prices, a quoted comma, deposits ignored, unknown share kept
{ const r = T.read(`Action,Time,ISIN,Ticker,Name,No. of shares,Price / share,Currency (Price / share),Exchange rate,Total,Currency (Total),ID\nDeposit,2025-01-01 09:00:00,,,,,,,,500.00,GBP,D1\nMarket buy,2025-01-02 09:00:00,GB00,LLOY,"Lloyds, Bank",100,54.5,GBX,1,54.77,GBP,E1\nLimit sell,2025-02-02 09:00:00,US67,NVDA,Nvidia,1.5,120,USD,1.25,"1,144.00",GBP,E2\nDividend (Ordinary),2025-03-02 09:00:00,US1,KO,Coca-Cola,3,0.5,USD,,1.10,GBP,\nMarket buy,2025-03-03 09:00:00,X,ZZZ,Unknown Co,2,5,EUR,,8.40,GBP,E3`, U);
  A.equal(r.kind, 'Trading 212'); A.equal(r.trades.length, 4); near(r.trades[0].p, .545); near(r.trades[0].tot, 54.77); A.equal(r.trades[1].k, 'sell'); near(r.trades[1].tot, 1144); A.equal(r.trades[2].k, 'div'); A.equal(r.trades[3].s, 'X:ZZZ'); }
// a plain spreadsheet with UK dates
{ const r = T.read('Date;Ticker;Type;Shares;Price;Fees\r\n03/02/2025;VUAG;Buy;10;95.20;1\r\n31/31/2025;VUAG;Buy;1;1;0', U); A.equal(r.trades[0].d, '2025-02-03'); A.equal(r.trades[0].s, 'VUAG.L'); A.equal(r.skipped.length, 1); }
A.equal(T.read('hello', U).kind, null);
console.log('All tracker tests passed');
