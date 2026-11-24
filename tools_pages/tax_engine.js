/* TechJobs360 salary tax engine (India, FY 2025-26 and FY 2026-27; Budget 2026 left these unchanged).
   Shared by the salary tools; tested by tools_pages/test_engine.js. Resident individuals below 60. */
var TJTax = (function () {
  function slabTax(income, slabs) {
    var tax = 0, prev = 0;
    for (var i = 0; i < slabs.length; i++) {
      var upto = slabs[i][0], rate = slabs[i][1];
      if (income > prev) tax += (Math.min(income, upto) - prev) * rate;
      prev = upto;
    }
    return tax;
  }
  var NEW = [[400000, 0], [800000, 0.05], [1200000, 0.10], [1600000, 0.15], [2000000, 0.20], [2400000, 0.25], [Infinity, 0.30]];
  var OLD = [[250000, 0], [500000, 0.05], [1000000, 0.20], [Infinity, 0.30]];
  function surchargeRate(income, regime) {
    if (income > 50000000 && regime === 'old') return 0.37;
    if (income > 20000000) return 0.25;
    if (income > 10000000) return 0.15;
    if (income > 5000000) return 0.10;
    return 0;
  }
  // Surcharge with marginal relief: tax + surcharge may not exceed tax at the threshold + income above it.
  function withSurcharge(income, regime, slabs) {
    var base = slabTax(income, slabs), r = surchargeRate(income, regime);
    if (!r) return { tax: base, surcharge: 0 };
    var thresholds = [5000000, 10000000, 20000000, 50000000].filter(function (t) { return t < income; });
    var t = thresholds[thresholds.length - 1];
    var atT = slabTax(t, slabs) * (1 + surchargeRate(t, regime));
    var total = Math.min(base * (1 + r), atT + (income - t));
    return { tax: base, surcharge: Math.max(0, total - base) };
  }
  // taxable = income after standard deduction (and, in the old regime, other deductions)
  function compute(taxable, regime) {
    taxable = Math.max(0, Math.round(taxable));
    var slabs = regime === 'old' ? OLD : NEW;
    var s = withSurcharge(taxable, regime, slabs);
    var tax = s.tax, rebate = 0;
    if (regime === 'new') {
      if (taxable <= 1200000) { rebate = tax; }
      else { var relief = Math.max(0, tax - (taxable - 1200000)); rebate = relief; } // marginal relief above 12 lakh
    } else if (taxable <= 500000) {
      rebate = Math.min(tax, 12500);
    }
    var afterRebate = Math.max(0, tax - rebate) + s.surcharge;
    var cess = afterRebate * 0.04;
    return { taxable: taxable, slabTax: tax, rebate: rebate, surcharge: s.surcharge, cess: cess, total: Math.round(afterRebate + cess) };
  }
  return { compute: compute, STD_NEW: 75000, STD_OLD: 50000 };
})();

/* CTC to in-hand. Employer PF and gratuity are part of CTC; employee PF, professional tax and income tax come out of gross. */
function tjInHand(o) {
  var ctc = Math.max(0, +o.ctc || 0), variable = Math.max(0, +o.variable || 0);
  var fixed = Math.max(0, ctc - variable);
  var basicPct = (+o.basicPct || 50) / 100;
  var basic = fixed * basicPct;
  var pfBase = o.pfCapped ? Math.min(basic, 15000 * 12) : basic;
  var empPF = o.noPF ? 0 : pfBase * 0.12;          // employer share, inside CTC
  var gratuity = o.noGratuity ? 0 : basic * 15 / 26 / 12; // accrual, inside CTC
  var gross = Math.max(0, fixed - empPF - gratuity); // paid as salary over 12 months
  var hra = basic * (o.metro ? 0.5 : 0.4);
  var special = Math.max(0, gross - basic - hra);
  var eePF = empPF;                                  // employee share equals employer share
  var pt = +o.ptYear || 0;
  var salaryIncome = gross + variable + (+o.otherIncome || 0);
  var taxNew = TJTax.compute(salaryIncome - TJTax.STD_NEW, 'new');
  var ded80c = Math.min(150000, (+o.sec80c || 0) + eePF);
  var hraEx = Math.min(+o.hraExempt || 0, hra);
  var oldTaxable = salaryIncome - TJTax.STD_OLD - pt - ded80c - Math.min(+o.sec80d || 0, 100000) - hraEx - Math.min(+o.homeLoan || 0, 200000);
  var taxOld = TJTax.compute(oldTaxable, 'old');
  var chosen = o.regime === 'old' ? taxOld : taxNew;
  var monthlyGross = gross / 12;
  var monthlyInHand = (gross - eePF - pt - chosen.total * (gross / Math.max(1, salaryIncome))) / 12;
  return {
    fixed: fixed, basic: basic, hra: hra, special: special, gross: gross, employerPF: empPF, gratuity: gratuity,
    employeePF: eePF, pt: pt, taxNew: taxNew, taxOld: taxOld, tax: chosen, monthlyGross: monthlyGross,
    monthlyInHand: monthlyInHand,
    annualInHand: gross + variable - eePF - pt - chosen.total
  };
}
if (typeof module !== 'undefined') module.exports = { TJTax: TJTax, tjInHand: tjInHand };
