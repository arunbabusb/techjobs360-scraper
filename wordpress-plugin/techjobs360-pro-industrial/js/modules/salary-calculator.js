/**
 * FY 2026-27 Indian Tech Salary & In-Hand Cashflow Engine
 * Incorporates Section 115BAC (New Tax Regime) with ₹75,000 Standard Deduction
 */
const SalaryCalculator = {
  calculate(ctcLpa, bonusLpa = 0, isMetro = true) {
    const annualCtc = Number(ctcLpa) * 100000;
    const annualBonus = (Number(bonusLpa) || 0) * 100000;
    const baseCtc = Math.max(0, annualCtc - annualBonus);

    // Standard Tech CTC Distribution
    const basicPay = baseCtc * 0.50; // 50% Basic standard
    const employerPf = Math.min(basicPay * 0.12, 1800 * 12); // Standard PF Employer
    const employeePf = employerPf; // Employee PF (Deducted from gross)
    const gratuity = basicPay * (15 / 26) / 12; // ~4.81% Gratuity component

    // Allowances
    const hra = isMetro ? basicPay * 0.50 : basicPay * 0.40;
    const specialAllowance = Math.max(0, baseCtc - (basicPay + employerPf + gratuity));

    // Gross Salary (for income tax computation)
    const grossSalary = basicPay + specialAllowance;

    // Standard Deductions
    const standardDeduction = 75000; // FY 2026-27 New Tax Regime update
    const professionalTax = 2400; // ₹200/mo

    // Taxable Income Calculation
    const taxableIncome = Math.max(0, grossSalary - standardDeduction);

    // FY 2026-27 Slabs (Section 115BAC)
    let rawTax = 0;
    if (taxableIncome <= 300000) {
      rawTax = 0;
    } else if (taxableIncome <= 700000) {
      rawTax = (taxableIncome - 300000) * 0.05;
    } else if (taxableIncome <= 1000000) {
      rawTax = (400000 * 0.05) + (taxableIncome - 700000) * 0.10;
    } else if (taxableIncome <= 1200000) {
      rawTax = (400000 * 0.05) + (300000 * 0.10) + (taxableIncome - 1000000) * 0.15;
    } else if (taxableIncome <= 1500000) {
      rawTax = (400000 * 0.05) + (300000 * 0.10) + (200000 * 0.15) + (taxableIncome - 1200000) * 0.20;
    } else {
      rawTax = (400000 * 0.05) + (300000 * 0.10) + (200000 * 0.15) + (300000 * 0.20) + (taxableIncome - 1500000) * 0.30;
    }

    // Section 87A Rebate for Taxable Income up to 7 Lakhs
    if (taxableIncome <= 700000) {
      rawTax = 0;
    }

    // 4% Health & Education Cess
    const cess = rawTax * 0.04;
    const totalAnnualTax = rawTax + cess;

    // Monthly In-Hand Cash Calculation
    const monthlyGross = grossSalary / 12;
    const monthlyPf = employeePf / 12;
    const monthlyPt = professionalTax / 12;
    const monthlyTds = totalAnnualTax / 12;

    const monthlyInHand = Math.max(0, monthlyGross - (monthlyPf + monthlyPt + monthlyTds));
    const annualInHand = monthlyInHand * 12;

    return {
      annualCtc,
      baseCtc,
      basicPay,
      specialAllowance,
      employerPf,
      employeePf,
      gratuity,
      standardDeduction,
      professionalTax,
      taxableIncome,
      totalAnnualTax,
      monthlyGross,
      monthlyPf,
      monthlyPt,
      monthlyTds,
      monthlyInHand,
      annualInHand
    };
  },

  formatInr(amount) {
    return new Intl.NumberFormat('en-IN', {
      style: 'currency',
      currency: 'INR',
      maximumFractionDigits: 0
    }).format(amount);
  },

  renderUI(containerId) {
    const container = document.getElementById(containerId);
    if (!container) return;

    container.innerHTML = `
      <div class="tj-tool-card">
        <div style="margin-bottom: 1.75rem;">
          <h2 style="font-size: 1.6rem; margin-bottom: 0.4rem;">💰 In-Hand Salary & Tax Simulator</h2>
          <p>Compute precise monthly take-home bank cashflow under <strong>FY 2026–27 New Tax Regime (Sec 115BAC)</strong> with ₹75k Standard Deduction.</p>
        </div>

        <div class="tj-calc-grid">
          <div>
            <div class="tj-form-group">
              <label class="tj-form-label">Total Annual CTC (in Lakhs ₹)</label>
              <input type="number" id="calc-ctc-input" class="tj-form-input" value="15" min="1" max="200" step="0.5" />
            </div>

            <div class="tj-form-group">
              <label class="tj-form-label">Variable / Joining Bonus (in Lakhs ₹, if any)</label>
              <input type="number" id="calc-bonus-input" class="tj-form-input" value="1.5" min="0" max="50" step="0.5" />
            </div>

            <div class="tj-form-group">
              <label class="tj-form-label">City Tier</label>
              <select id="calc-city-select" class="tj-form-input">
                <option value="metro">Metro (Bengaluru, Mumbai, Delhi, Hyderabad, Pune, Chennai)</option>
                <option value="non-metro">Non-Metro / Tier-2 City</option>
              </select>
            </div>

            <div style="margin-top: 1.5rem; padding: 1rem; background: var(--highlight); border-radius: var(--radius-md); border: 1px solid rgba(79, 70, 229, 0.2);">
              <div style="font-size: 0.85rem; font-weight: 700; color: var(--brand-primary); margin-bottom: 0.3rem;">💡 2026 Tax Law Reference</div>
              <div style="font-size: 0.82rem; color: var(--text-secondary);">Tax rebate under Sec 87A is full zero tax for net taxable income up to ₹7,00,000. Standard deduction is ₹75,000.</div>
            </div>
          </div>

          <div>
            <div class="tj-results-card">
              <div class="tj-takehome-highlight">
                <div style="font-size: 0.88rem; font-weight: 600; color: var(--text-muted);">Estimated Monthly In-Hand Cash</div>
                <div class="tj-takehome-val" id="res-monthly-inhand">₹94,850</div>
                <div style="font-size: 0.82rem; color: var(--text-secondary);" id="res-annual-inhand">Annual Net Take-home: ₹11,38,200</div>
              </div>

              <!-- Visual Breakdown Bar -->
              <div style="font-size: 0.82rem; font-weight: 700; color: var(--text-muted); display: flex; justify-content: space-between;">
                <span>Take-Home (Cash)</span>
                <span>Taxes & Deductions</span>
              </div>
              <div class="tj-breakdown-bar">
                <div class="bar-segment-takehome" id="bar-takehome" style="width: 78%;"></div>
                <div class="bar-segment-tax" id="bar-tax" style="width: 14%;"></div>
                <div class="bar-segment-pf" id="bar-pf" style="width: 8%;"></div>
              </div>

              <table class="tj-breakdown-table">
                <tbody>
                  <tr>
                    <td>Monthly Gross Salary</td>
                    <td id="res-monthly-gross">₹1,12,500</td>
                  </tr>
                  <tr>
                    <td>Monthly Employee PF (12%)</td>
                    <td id="res-monthly-pf" style="color: var(--warning);">- ₹1,800</td>
                  </tr>
                  <tr>
                    <td>Professional Tax (PT)</td>
                    <td id="res-monthly-pt" style="color: var(--warning);">- ₹200</td>
                  </tr>
                  <tr>
                    <td>Monthly TDS (Income Tax)</td>
                    <td id="res-monthly-tds" style="color: var(--danger);">- ₹15,650</td>
                  </tr>
                  <tr style="font-weight: 700;">
                    <td>Total Annual Income Tax (Sec 115BAC)</td>
                    <td id="res-annual-tax" style="color: var(--danger);">₹1,87,800</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    `;

    // Bind event listeners for real-time recalculation
    const ctcInput = document.getElementById('calc-ctc-input');
    const bonusInput = document.getElementById('calc-bonus-input');
    const citySelect = document.getElementById('calc-city-select');

    const updateCalc = () => {
      const ctc = parseFloat(ctcInput.value) || 0;
      const bonus = parseFloat(bonusInput.value) || 0;
      const isMetro = citySelect.value === 'metro';

      const res = this.calculate(ctc, bonus, isMetro);

      document.getElementById('res-monthly-inhand').innerText = this.formatInr(res.monthlyInHand);
      document.getElementById('res-annual-inhand').innerText = `Annual Net Take-home: ${this.formatInr(res.annualInHand)}`;
      document.getElementById('res-monthly-gross').innerText = this.formatInr(res.monthlyGross);
      document.getElementById('res-monthly-pf').innerText = `- ${this.formatInr(res.monthlyPf)}`;
      document.getElementById('res-monthly-pt').innerText = `- ${this.formatInr(res.monthlyPt)}`;
      document.getElementById('res-monthly-tds').innerText = `- ${this.formatInr(res.monthlyTds)}`;
      document.getElementById('res-annual-tax').innerText = this.formatInr(res.totalAnnualTax);

      // Width segments
      const total = res.monthlyGross || 1;
      const takehomePct = Math.min(100, Math.max(0, (res.monthlyInHand / total) * 100));
      const taxPct = Math.min(100, Math.max(0, (res.monthlyTds / total) * 100));
      const pfPct = Math.min(100, Math.max(0, (res.monthlyPf / total) * 100));

      document.getElementById('bar-takehome').style.width = `${takehomePct}%`;
      document.getElementById('bar-tax').style.width = `${taxPct}%`;
      document.getElementById('bar-pf').style.width = `${pfPct}%`;
    };

    ctcInput.addEventListener('input', updateCalc);
    bonusInput.addEventListener('input', updateCalc);
    citySelect.addEventListener('change', updateCalc);

    updateCalc();
  }
};
