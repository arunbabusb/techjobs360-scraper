const { TJTax, tjInHand } = require('./tax_engine.js');
const assert = (c, m) => { if (!c) { console.error('FAIL', m); process.exitCode = 1; } else console.log('ok  ', m); };
const n = (t, r) => TJTax.compute(t, r).total;
// New regime (sources: caclubindia FY 2026-27 reference; cleartax)
assert(n(1200000, 'new') === 0, '12L taxable new = 0 (87A)');
assert(n(1250000, 'new') === 52000, '12.5L new = 50,000 + cess = 52,000 (marginal relief)');
assert(n(1500000, 'new') === 109200, '15L new = 20k+40k+45k = 1,05,000 + cess = 1,09,200');
assert(n(1210000, 'new') === 10400, '12.1L new = 10,000 + 4% cess');
assert(n(2400000, 'new') === Math.round(300000 * 1.04), '24L new = 3,00,000 + cess');
// Old regime
assert(n(500000, 'old') === 0, '5L old = 0 (87A 12,500)');
assert(n(1000000, 'old') === Math.round(112500 * 1.04), '10L old = 1,12,500 + cess');
assert(n(500001, 'old') === Math.round(12500.2 * 1.04), '5L + 1 old loses rebate');
// Surcharge marginal relief just above 50L (new): tax(50L)=10,80,000; at 50.1L total before cess <= 10,80,000 + 10,000
const s = TJTax.compute(5010000, 'new');
assert(Math.abs(s.slabTax + s.surcharge - 1090000) < 1, '50.1L new surcharge relief caps at 10,90,000');
// CTC 12L, basic 50%, PF on full basic, metro
const r = tjInHand({ ctc: 1200000, basicPct: 50, metro: true, ptYear: 2400, regime: 'new' });
console.log('12L CTC:', Math.round(r.gross), 'gross;', r.taxNew.total, 'tax new;', Math.round(r.monthlyInHand), '/mo in hand');
assert(r.taxNew.total === 0, '12L CTC new regime: zero tax');
assert(Math.round(r.employerPF) === 72000 && Math.round(r.gratuity) === 28846, 'employer PF 72,000; gratuity 28,846 (basic x 15/26 a year)');
