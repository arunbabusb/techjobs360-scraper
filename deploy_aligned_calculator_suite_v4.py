import os
import sys
import json
import base64
import urllib.request
import re
import time

sys.stdout.reconfigure(encoding='utf-8')

WP_URL      = "https://www.techjobs360.com"
WP_USERNAME = "admin"
WP_APP_PASS = "***REMOVED***"

creds = base64.b64encode(f"{WP_USERNAME}:{WP_APP_PASS}".encode()).decode()
headers = {
    "Authorization": f"Basic {creds}",
    "Content-Type": "application/json",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
}

# ==============================================================================
# 1. CORE JAVASCRIPT ENGINE (100% Bulletproof, Zero HTML Entity Sensitivity)
# ==============================================================================
calculator_core_js = """<script id="tj360-core-calculator-engine">
(function() {
    'use strict';

    window.currentRegime = 'new';
    window.currentTab = 'inhand';

    window.tjSwitchTab = function(tab) {
        window.currentTab = tab;
        var btnInhand = document.getElementById('tab-btn-inhand');
        var btnHike = document.getElementById('tab-btn-hike');
        var paneInhand = document.getElementById('tab-pane-inhand');
        var paneHike = document.getElementById('tab-pane-hike');

        if (!btnInhand || !btnHike || !paneInhand || !paneHike) return;

        if (tab === 'inhand') {
            btnInhand.style.background = '#2563eb';
            btnInhand.style.color = '#ffffff';
            btnInhand.style.boxShadow = '0 2px 8px rgba(37,99,235,0.3)';
            btnHike.style.background = 'transparent';
            btnHike.style.color = '#475569';
            btnHike.style.boxShadow = 'none';
            paneInhand.style.display = 'block';
            paneHike.style.display = 'none';
            window.tjCalc();
        } else {
            btnHike.style.background = '#2563eb';
            btnHike.style.color = '#ffffff';
            btnHike.style.boxShadow = '0 2px 8px rgba(37,99,235,0.3)';
            btnInhand.style.background = 'transparent';
            btnInhand.style.color = '#475569';
            btnInhand.style.boxShadow = 'none';
            paneHike.style.display = 'block';
            paneInhand.style.display = 'none';
            window.tjCalcHikeSuite();
        }
    };

    window.tjSetBreakdownView = function(view) {
        var btnSum = document.getElementById('btn-view-summary');
        var btnPay = document.getElementById('btn-view-payslip');
        var viewSum = document.getElementById('view-summary');
        var viewPay = document.getElementById('view-payslip');
        if (!btnSum || !btnPay || !viewSum || !viewPay) return;

        if (view === 'summary') {
            btnSum.style.background = '#eff6ff';
            btnSum.style.color = '#2563eb';
            btnSum.style.borderColor = '#2563eb';
            btnPay.style.background = '#ffffff';
            btnPay.style.color = '#475569';
            btnPay.style.borderColor = '#cbd5e1';
            viewSum.style.display = 'block';
            viewPay.style.display = 'none';
        } else {
            btnPay.style.background = '#eff6ff';
            btnPay.style.color = '#2563eb';
            btnPay.style.borderColor = '#2563eb';
            btnSum.style.background = '#ffffff';
            btnSum.style.color = '#475569';
            btnSum.style.borderColor = '#cbd5e1';
            viewPay.style.display = 'block';
            viewSum.style.display = 'none';
        }
    };

    window.tjSetRegime = function(regime) {
        window.currentRegime = regime;
        var newBtn = document.getElementById('regime-new-btn');
        var oldBtn = document.getElementById('regime-old-btn');
        var oldInputs = document.getElementById('old-regime-inputs');
        var badge = document.getElementById('badge-regime-active');

        if (regime === 'new') {
            if (newBtn) {
                newBtn.style.border = '2px solid #2563eb';
                newBtn.style.background = '#eff6ff';
                var d = newBtn.querySelector('div:first-child');
                if (d) d.style.color = '#2563eb';
            }
            if (oldBtn) {
                oldBtn.style.border = '2px solid #e2e8f0';
                oldBtn.style.background = '#ffffff';
                var d2 = oldBtn.querySelector('div:first-child');
                if (d2) d2.style.color = '#64748b';
            }
            if (oldInputs) oldInputs.style.display = 'none';
            if (badge) badge.innerText = 'New Regime (FY 26-27)';
        } else {
            if (oldBtn) {
                oldBtn.style.border = '2px solid #2563eb';
                oldBtn.style.background = '#eff6ff';
                var d3 = oldBtn.querySelector('div:first-child');
                if (d3) d3.style.color = '#2563eb';
            }
            if (newBtn) {
                newBtn.style.border = '2px solid #e2e8f0';
                newBtn.style.background = '#ffffff';
                var d4 = newBtn.querySelector('div:first-child');
                if (d4) d4.style.color = '#64748b';
            }
            if (oldInputs) oldInputs.style.display = 'block';
            if (badge) badge.innerText = 'Old Regime (with 80C/80D)';
        }
        window.tjCalc();
    };

    window.tjSetCTC = function(val) {
        var num = parseFloat(val) || 0;
        var input = document.getElementById('tj-ctc');
        if (input) input.value = num;
        window.tjSyncSlider(num);
        window.tjCalc();
    };

    window.tjHandleSlider = function(val) {
        var num = parseFloat(val) || 0;
        var input = document.getElementById('tj-ctc');
        if (input) input.value = num;
        window.tjSyncSlider(num);
        window.tjCalc();
    };

    window.tjHandleInput = function(val) {
        var num = parseFloat(val) || 0;
        window.tjSyncSlider(num);
        window.tjCalc();
    };

    window.tjSyncSlider = function(val) {
        var num = parseFloat(val) || 0;
        var slider = document.getElementById('tj-ctc-slider');
        if (slider) {
            var min = parseFloat(slider.min) || 100000;
            var max = parseFloat(slider.max) || 10000000;
            if (num >= min) {
                if (num <= max) {
                    slider.value = num;
                }
            }
        }
        var badge = document.getElementById('ctc-val-badge');
        if (badge) {
            badge.innerText = '₹' + Math.round(num).toLocaleString('en-IN') + ' / yr';
        }
    };

    window.tjCalculateTaxNew = function(grossAnnual) {
        var taxable = Math.max(0, grossAnnual - 75000); // Standard Deduction = ₹75,000 (Section 16(ia))
        if (taxable <= 700000) return 0; // Section 87A rebate gives 100% tax relief up to 7L taxable
        
        var tax = 0;
        if (taxable > 1500000) {
            tax = 140000 + (taxable - 1500000) * 0.30;
        } else if (taxable > 1200000) {
            tax = 80000 + (taxable - 1200000) * 0.20;
        } else if (taxable > 1000000) {
            tax = 50000 + (taxable - 1000000) * 0.15;
        } else if (taxable > 700000) {
            tax = 20000 + (taxable - 700000) * 0.10;
        } else if (taxable > 300000) {
            tax = (taxable - 300000) * 0.05;
        }

        // Marginal relief under Section 115BAC: tax cannot exceed excess income over ₹7,00,000
        if (taxable > 700000) {
            if (taxable < 722223) {
                tax = Math.min(tax, taxable - 700000);
            }
        }
        return tax * 1.04; // 4% Health & Education Cess
    };

    window.tjCalculateTaxOld = function(grossAnnual, exemptions) {
        var sec80c = 150000;
        var sec80d = 25000;
        var hraExempt = 0;

        if (exemptions) {
            if (exemptions.sec80c !== undefined) sec80c = exemptions.sec80c;
            if (exemptions.sec80d !== undefined) sec80d = exemptions.sec80d;
            if (exemptions.hraExempt !== undefined) hraExempt = exemptions.hraExempt;
        } else {
            var el80c = document.getElementById('tj-80c');
            var el80d = document.getElementById('tj-80d');
            var elHra = document.getElementById('tj-hra-exempt');
            if (el80c) sec80c = parseFloat(el80c.value) || 0;
            if (el80d) sec80d = parseFloat(el80d.value) || 0;
            if (elHra) hraExempt = parseFloat(elHra.value) || 0;
        }
        
        var taxable = Math.max(0, grossAnnual - (50000 + sec80c + sec80d + hraExempt));
        if (taxable <= 500000) return 0; // Section 87A rebate up to 5L taxable under Old Regime
        
        var tax = 0;
        if (taxable > 1000000) {
            tax = 112500 + (taxable - 1000000) * 0.30;
        } else if (taxable > 500000) {
            tax = 12500 + (taxable - 500000) * 0.20;
        } else if (taxable > 250000) {
            tax = (taxable - 250000) * 0.05;
        }
        return tax * 1.04; // 4% Cess
    };

    window.tjComputePayroll = function(ctc, bonus, city, epfModel, regime, exemptions) {
        ctc = parseFloat(ctc) || 0;
        bonus = parseFloat(bonus) || 0;
        city = city || 'bangalore';
        epfModel = epfModel || 'actual';
        regime = regime || 'new';

        var fixedCTC = Math.max(0, ctc - bonus);
        var basicAnnual = fixedCTC * 0.40;
        var hraAnnual = basicAnnual * 0.50;

        var employerPFAnnual = (epfModel === 'actual') ? (basicAnnual * 0.12) : (Math.min(basicAnnual, 180000) * 0.12);
        var gratuityAccrualAnnual = (basicAnnual / 12) * (15 / 26);
        var specialAllowanceAnnual = Math.max(0, fixedCTC - (basicAnnual + hraAnnual + employerPFAnnual + gratuityAccrualAnnual));
        var grossAnnual = basicAnnual + hraAnnual + specialAllowanceAnnual;

        var employeePFAnnual = (epfModel === 'actual') ? (basicAnnual * 0.12) : (Math.min(basicAnnual, 180000) * 0.12);

        var ptMonthly = 200;
        if (city === 'ncr') ptMonthly = 0;
        else if (city === 'chennai') ptMonthly = 208;
        var ptAnnual = ptMonthly * 12;

        var taxNew = window.tjCalculateTaxNew(grossAnnual);
        var taxOld = window.tjCalculateTaxOld(grossAnnual, exemptions);
        var activeTax = (regime === 'new') ? taxNew : taxOld;

        var annualInHand = Math.max(0, grossAnnual - (employeePFAnnual + ptAnnual + activeTax));
        var monthlyInHand = annualInHand / 12;
        var totalMonthlyDeductions = (employeePFAnnual + ptAnnual + activeTax) / 12;

        return {
            ctc: ctc,
            fixedCTC: fixedCTC,
            basicAnnual: basicAnnual,
            hraAnnual: hraAnnual,
            specialAllowanceAnnual: specialAllowanceAnnual,
            grossAnnual: grossAnnual,
            employerPFAnnual: employerPFAnnual,
            gratuityAccrualAnnual: gratuityAccrualAnnual,
            employeePFAnnual: employeePFAnnual,
            ptMonthly: ptMonthly,
            ptAnnual: ptAnnual,
            taxNew: taxNew,
            taxOld: taxOld,
            activeTax: activeTax,
            annualInHand: annualInHand,
            monthlyInHand: monthlyInHand,
            totalMonthlyDeductions: totalMonthlyDeductions
        };
    };

    window.tjCalc = function() {
        var ctcInput = document.getElementById('tj-ctc');
        var ctc = 1200000;
        if (ctcInput) ctc = parseFloat(ctcInput.value) || 1200000;

        var bonus = 0;
        var bonusInput = document.getElementById('tj-bonus');
        if (bonusInput) bonus = parseFloat(bonusInput.value) || 0;

        var city = 'bangalore';
        var citySelect = document.getElementById('tj-city');
        if (citySelect) city = citySelect.value || 'bangalore';

        var epfModel = 'actual';
        var epfSelect = document.getElementById('tj-epf-model');
        if (epfSelect) epfModel = epfSelect.value || 'actual';

        var p = window.tjComputePayroll(ctc, bonus, city, epfModel, window.currentRegime);

        function setText(id, text) {
            var el = document.getElementById(id);
            if (el) el.innerText = text;
        }

        // Hero Results
        setText('res-monthly', '₹' + Math.round(p.monthlyInHand).toLocaleString('en-IN') + ' / mo');
        setText('res-annual', 'Annual Take-Home: ₹' + Math.round(p.annualInHand).toLocaleString('en-IN') + ' / yr');
        setText('res-total-deductions', '-₹' + Math.round(p.totalMonthlyDeductions).toLocaleString('en-IN') + ' / mo');
        setText('res-annual-tax', '₹' + Math.round(p.activeTax).toLocaleString('en-IN') + ' / yr');

        // Summary Breakdown
        setText('res-basic', '₹' + Math.round(p.basicAnnual / 12).toLocaleString('en-IN'));
        setText('res-hra', '₹' + Math.round(p.hraAnnual / 12).toLocaleString('en-IN'));
        setText('res-special', '₹' + Math.round(p.specialAllowanceAnnual / 12).toLocaleString('en-IN'));
        setText('res-gross', '₹' + Math.round(p.grossAnnual / 12).toLocaleString('en-IN'));
        setText('res-epf', '-₹' + Math.round(p.employeePFAnnual / 12).toLocaleString('en-IN'));
        setText('res-tax-monthly', '-₹' + Math.round(p.activeTax / 12).toLocaleString('en-IN'));
        setText('res-pt', '-₹' + Math.round(p.ptMonthly).toLocaleString('en-IN'));
        setText('res-net-final', '₹' + Math.round(p.monthlyInHand).toLocaleString('en-IN') + ' / mo');

        // Pay Slip View
        setText('ps-basic', '₹' + Math.round(p.basicAnnual / 12).toLocaleString('en-IN'));
        setText('ps-hra', '₹' + Math.round(p.hraAnnual / 12).toLocaleString('en-IN'));
        setText('ps-special', '₹' + Math.round(p.specialAllowanceAnnual / 12).toLocaleString('en-IN'));
        setText('ps-gross', '₹' + Math.round(p.grossAnnual / 12).toLocaleString('en-IN'));
        setText('ps-epf', '₹' + Math.round(p.employeePFAnnual / 12).toLocaleString('en-IN'));
        setText('ps-pt', '₹' + Math.round(p.ptMonthly).toLocaleString('en-IN'));
        setText('ps-tax', '₹' + Math.round(p.activeTax / 12).toLocaleString('en-IN'));
        setText('ps-deductions', '₹' + Math.round(p.totalMonthlyDeductions).toLocaleString('en-IN'));
        setText('ps-net', '₹' + Math.round(p.monthlyInHand).toLocaleString('en-IN'));

        // Regime Comparison Banner
        var diff = Math.round(Math.abs(p.taxOld - p.taxNew));
        var alertDiv = document.getElementById('res-regime-alert');
        if (alertDiv) {
            if (p.taxNew < p.taxOld) {
                alertDiv.innerHTML = '<div>✨ You save <strong style="color:#15803d;">₹' + diff.toLocaleString('en-IN') + '</strong> per year under the <strong>New Tax Regime</strong>!</div><span style="font-size:12px;background:#dcfce7;padding:3px 8px;border-radius:6px;color:#166534;font-weight:700;">Recommended</span>';
            } else if (p.taxOld < p.taxNew) {
                alertDiv.innerHTML = '<div>✨ You save <strong style="color:#15803d;">₹' + diff.toLocaleString('en-IN') + '</strong> per year under the <strong>Old Tax Regime</strong> (with deductions).</div><span style="font-size:12px;background:#fef3c7;padding:3px 8px;border-radius:6px;color:#92400e;font-weight:700;">Exemptions Applied</span>';
            } else {
                alertDiv.innerHTML = '<div>⚖️ Both New &amp; Old Regimes yield equal tax for this income level.</div>';
            }
        }

        // WhatsApp Share Link
        var waText = encodeURIComponent('Checked my in-hand salary on TechJobs360: On a ₹' + (ctc/100000).toFixed(1) + ' LPA CTC, monthly in-hand is ₹' + Math.round(p.monthlyInHand).toLocaleString('en-IN') + '! Calculate yours here: https://www.techjobs360.com/in-hand-salary-calculator/');
        var waBtn = document.getElementById('btn-share-wa');
        if (waBtn) waBtn.href = 'https://api.whatsapp.com/send?text=' + waText;

        // City Savings
        window.tjCalcCitySavings(p.monthlyInHand);
    };

    window.tjCalcCitySavings = function(forcedInHand) {
        var inHandMonthly = 83367;
        if (forcedInHand !== undefined && forcedInHand !== null) {
            inHandMonthly = forcedInHand;
        } else {
            var netEl = document.getElementById('res-net-final');
            if (netEl) {
                var txt = netEl.innerText.replace(/[^0-9]/g, '');
                inHandMonthly = parseFloat(txt) || 83367;
            }
        }
        var citySelect = document.getElementById('col-city');
        var city = 'bengaluru';
        if (citySelect) city = citySelect.value || 'bengaluru';

        var rent = 22000;
        var bills = 15000;

        if (city === 'bengaluru') { rent = 22000; bills = 15000; }
        else if (city === 'hyderabad') { rent = 17500; bills = 13000; }
        else if (city === 'pune') { rent = 16000; bills = 12500; }
        else if (city === 'gurgaon') { rent = 24000; bills = 16000; }
        else if (city === 'mumbai') { rent = 32000; bills = 18000; }
        else if (city === 'remote') { rent = 9000; bills = 8000; }

        var savings = Math.max(0, inHandMonthly - (rent + bills));

        var elInhand = document.getElementById('col-inhand');
        if (elInhand) elInhand.innerText = '₹' + Math.round(inHandMonthly).toLocaleString('en-IN');
        var elRent = document.getElementById('col-rent');
        if (elRent) elRent.innerText = '-₹' + rent.toLocaleString('en-IN');
        var elBills = document.getElementById('col-bills');
        if (elBills) elBills.innerText = '-₹' + bills.toLocaleString('en-IN');
        var elSavings = document.getElementById('col-savings');
        if (elSavings) elSavings.innerText = '₹' + Math.round(savings).toLocaleString('en-IN') + ' / mo';
    };

    window.tjSetQuickHike = function(pct) {
        var slider = document.getElementById('hike-slider');
        if (slider) slider.value = pct;
        var badge = document.getElementById('hike-percent-badge');
        if (badge) badge.innerText = pct + '% Hike';
        window.tjCalcHikeSuite();
    };

    window.tjCalcHikeSuite = function() {
        var currCTC = 1000000;
        var currCtcEl = document.getElementById('hike-current-ctc');
        if (currCtcEl) currCTC = parseFloat(currCtcEl.value) || 1000000;

        var hikePct = 35;
        var hikeSliderEl = document.getElementById('hike-slider');
        if (hikeSliderEl) hikePct = parseFloat(hikeSliderEl.value) || 35;
        
        var newCTC = currCTC * (1 + hikePct / 100);

        var currP = window.tjComputePayroll(currCTC, 0, 'bangalore', 'actual', 'new');
        var newP = window.tjComputePayroll(newCTC, 0, 'bangalore', 'actual', 'new');

        var monthlyGain = Math.max(0, newP.monthlyInHand - currP.monthlyInHand);
        var annualGain = monthlyGain * 12;

        function setText(id, text) {
            var el = document.getElementById(id);
            if (el) el.innerText = text;
        }

        setText('hike-current-inhand', '₹' + Math.round(currP.monthlyInHand).toLocaleString('en-IN') + '/mo');
        setText('hike-res-new-ctc', '₹' + Math.round(newCTC).toLocaleString('en-IN'));
        setText('hike-res-new-inhand', '₹' + Math.round(newP.monthlyInHand).toLocaleString('en-IN') + ' / mo');
        setText('hike-res-gain', '+₹' + Math.round(monthlyGain).toLocaleString('en-IN') + ' / mo');

        var verdictDiv = document.getElementById('hike-verdict');
        if (verdictDiv) {
            if (hikePct >= 40) {
                verdictDiv.innerHTML = '🔥 <strong>Exceptional Offer (' + hikePct + '% Hike):</strong> You take home an additional <strong>₹' + Math.round(annualGain).toLocaleString('en-IN') + ' clean cash</strong> every year post-tax. Strongly recommended to accept.';
            } else if (hikePct >= 25) {
                verdictDiv.innerHTML = '💡 <strong>Solid Market Offer (' + hikePct + '% Hike):</strong> Gives you <strong>+₹' + Math.round(monthlyGain).toLocaleString('en-IN') + ' more cash</strong> in bank every month. A healthy step forward.';
            } else {
                verdictDiv.innerHTML = '⚠️ <strong>Conservative Hike (' + hikePct + '%):</strong> Post-tax gain is +₹' + Math.round(monthlyGain).toLocaleString('en-IN') + '/mo. Consider negotiating closer to 30–35% based on tech benchmarks.';
            }
        }
    };

    window.tjCopySalarySummary = function() {
        var ctc = '₹12,00,000';
        var inHand = '₹83,367 / mo';
        var annual = '';
        var badge = document.getElementById('ctc-val-badge');
        var resM = document.getElementById('res-monthly');
        var resA = document.getElementById('res-annual');
        if (badge) ctc = badge.innerText;
        if (resM) inHand = resM.innerText;
        if (resA) annual = resA.innerText;

        var txt = 'TechJobs360 Salary Summary:\\nAnnual CTC: ' + ctc + '\\nMonthly In-Hand: ' + inHand + '\\n' + annual + '\\nCalculate yours: https://www.techjobs360.com/in-hand-salary-calculator/';
        if (navigator.clipboard && navigator.clipboard.writeText) {
            navigator.clipboard.writeText(txt).then(function() {
                alert("✓ Salary summary copied to clipboard!");
            });
        }
    };

    window.tjPrintPaySlip = function() {
        window.tjSetBreakdownView('payslip');
        window.print();
    };

    function init() {
        if (window.currentTab === 'hike') {
            window.tjCalcHikeSuite();
        } else {
            window.tjCalc();
        }
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
    setTimeout(init, 300);
})();
</script>"""

# ==============================================================================
# 2. GENERATE COMPLETE CALCULATOR HTML WITH HARMONIOUSLY ALIGNED ADS
# ==============================================================================
def generate_calculator_html(default_tab="inhand"):
    is_hike = (default_tab == "hike")
    inhand_btn_style = "flex: 1; padding: 12px 16px; border-radius: 10px; font-size: 14.5px; font-weight: 700; border: none; cursor: pointer; background: transparent; color: #475569; transition: all 0.2s;" if is_hike else "flex: 1; padding: 12px 16px; border-radius: 10px; font-size: 14.5px; font-weight: 700; border: none; cursor: pointer; background: #2563eb; color: #ffffff; box-shadow: 0 2px 8px rgba(37,99,235,0.3); transition: all 0.2s;"
    hike_btn_style = "flex: 1; padding: 12px 16px; border-radius: 10px; font-size: 14.5px; font-weight: 700; border: none; cursor: pointer; background: #2563eb; color: #ffffff; box-shadow: 0 2px 8px rgba(37,99,235,0.3); transition: all 0.2s;" if is_hike else "flex: 1; padding: 12px 16px; border-radius: 10px; font-size: 14.5px; font-weight: 700; border: none; cursor: pointer; background: transparent; color: #475569; transition: all 0.2s;"
    
    inhand_pane_display = "none" if is_hike else "block"
    hike_pane_display = "block" if is_hike else "none"

    html = f"""<!-- wp:html -->
<div class="tj360-calculator-root" style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Inter', Helvetica, Arial, sans-serif; max-width: 1180px; margin: 0 auto; color: #0f172a; line-height: 1.6;">

    <style>
    /* Responsive Layout Overrides */
    @media (max-width: 768px) {{
        .tj360-calculator-root {{ padding: 4px 6px !important; }}
        .tj360-calc-hero {{ padding: 22px 14px !important; border-radius: 14px !important; margin-bottom: 16px !important; }}
        .tj360-calc-grid {{ grid-template-columns: 1fr !important; gap: 16px !important; }}
        .tj360-calc-card {{ padding: 18px 14px !important; border-radius: 14px !important; }}
        .tj360-tabs-box {{ width: 100% !important; max-width: 100% !important; }}
        .tj360-payslip-grid {{ grid-template-columns: 1fr !important; gap: 12px !important; }}
        .tj360-col-grid {{ grid-template-columns: 1fr 1fr !important; gap: 8px !important; }}
    }}
    @media (max-width: 480px) {{
        .tj360-col-grid {{ grid-template-columns: 1fr !important; }}
    }}

    /* Guaranteed Center Alignment for All Ads inside Calculator Root */
    .tj360-calculator-root .tj360-calc-ad-slot {{
        display: flex !important;
        flex-direction: column !important;
        align-items: center !important;
        justify-content: center !important;
        margin: 28px auto !important;
        max-width: 980px !important;
        width: 100% !important;
        background: #f8fafc !important;
        border: 1.5px solid #e2e8f0 !important;
        border-radius: 16px !important;
        padding: 16px 14px 14px !important;
        box-sizing: border-box !important;
        text-align: center !important;
        overflow: hidden !important;
        box-shadow: 0 4px 16px rgba(0,0,0,0.02) !important;
    }}
    .tj360-calculator-root .tj360-calc-ad-slot .tj360-ad-label {{
        display: block !important;
        font-size: 11px !important;
        font-weight: 700 !important;
        letter-spacing: 0.08em !important;
        text-transform: uppercase !important;
        color: #94a3b8 !important;
        margin-bottom: 10px !important;
        line-height: 1 !important;
        text-align: center !important;
    }}
    .tj360-calculator-root .tj360-calc-ad-slot ins.adsbygoogle {{
        display: block !important;
        margin: 0 auto !important;
        text-align: center !important;
        width: 100% !important;
        max-width: 100% !important;
        min-height: 90px !important;
    }}
    @media (max-width: 768px) {{
        .tj360-calculator-root .tj360-calc-ad-slot {{
            margin: 20px auto !important;
            padding: 12px 8px 10px !important;
            border-radius: 12px !important;
        }}
        .tj360-calculator-root .tj360-calc-ad-slot ins.adsbygoogle {{
            min-height: 100px !important;
        }}
    }}

    /* Prevent Auto Ads from Disordering Internal Calculator Components */
    .tj360-calculator-root .tj360-calc-grid > .google-auto-placed,
    .tj360-calculator-root .tj360-calc-card .google-auto-placed,
    .tj360-calculator-root .tj360-col-grid .google-auto-placed,
    .tj360-calculator-root .tj360-payslip-grid .google-auto-placed,
    .tj360-calculator-root .tj360-tabs-box .google-auto-placed,
    .tj360-calculator-root #old-regime-inputs .google-auto-placed,
    .tj360-calculator-root .tj360-calc-hero .google-auto-placed {{
        display: none !important;
    }}
    </style>

    <!-- Top Hero Header -->
    <div class="tj360-calc-hero" style="background: linear-gradient(135deg, #ffffff 0%, #f8fafc 100%); border: 2px solid #e2e8f0; border-radius: 20px; padding: 36px 28px; margin-bottom: 24px; text-align: center; box-shadow: 0 10px 25px rgba(0,0,0,0.03);">
        <span style="background: #eff6ff; color: #2563eb; font-size: 12.5px; font-weight: 700; text-transform: uppercase; letter-spacing: 1px; padding: 6px 16px; border-radius: 20px; display: inline-block; margin-bottom: 12px; border: 1px solid #bfdbfe;">Verified for FY 2025&ndash;26 &amp; FY 2026&ndash;27 Budget Slabs (Sec 115BAC)</span>
        <h1 style="margin: 0 0 12px 0; font-size: clamp(24px, 4vw, 36px); font-weight: 800; color: #0f172a; line-height: 1.2; letter-spacing: -0.025em;">Indian In-Hand Salary &amp; Take-Home Calculator</h1>
        <p style="margin: 0 auto; max-width: 780px; font-size: 15px; color: #475569; line-height: 1.65;">Calculate exact monthly take-home cash from your Annual CTC with precise statutory deductions: EPF (12%), Gratuity (4.81% annual accrual), Professional Tax, and revised New vs Old Tax regime comparison with the &#8377;75,000 Standard Deduction.</p>
    </div>

    <!-- AD SLOT 1: TOP LEADERBOARD (Symmetrically Centered Below Hero) -->
    <div class="tj360-calc-ad-slot tj360-ad-top">
        <span class="tj360-ad-label">Advertisement</span>
        <ins class="adsbygoogle"
             style="display:block"
             data-ad-client="ca-pub-8459363476525914"
             data-ad-format="auto"
             data-full-width-responsive="true"></ins>
        <script>(adsbygoogle = window.adsbygoogle || []).push({{}});</script>
    </div>

    <!-- Mode Tabs: In-Hand Calculator vs Job Offer Hike Comparator -->
    <div style="display: flex; justify-content: center; margin-bottom: 26px;">
        <div class="tj360-tabs-box" style="background: #f1f5f9; padding: 6px; border-radius: 14px; display: inline-flex; gap: 8px; border: 1px solid #e2e8f0; width: 100%; max-width: 580px;">
            <button type="button" id="tab-btn-inhand" onclick="window.tjSwitchTab('inhand')" style="{inhand_btn_style}">In-Hand Salary &amp; Pay Slip</button>
            <button type="button" id="tab-btn-hike" onclick="window.tjSwitchTab('hike')" style="{hike_btn_style}">Offer Hike &amp; Switch Comparator</button>
        </div>
    </div>

    <!-- TAB 1: IN-HAND SALARY & PAY SLIP GENERATOR -->
    <div id="tab-pane-inhand" style="display: {inhand_pane_display};">
        <div class="tj360-calc-grid" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 340px), 1fr)); gap: 28px; margin-bottom: 32px;">
            
            <!-- Left Column: Input Controls -->
            <div class="tj360-calc-card" style="background: #ffffff; border: 2px solid #e2e8f0; border-radius: 18px; padding: 28px; box-shadow: 0 4px 20px rgba(0,0,0,0.03);">
                <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 22px; border-bottom: 2px solid #f1f5f9; padding-bottom: 12px;">
                    <h3 style="margin: 0; font-size: 18px; font-weight: 700; color: #0f172a;">Salary Input Details</h3>
                    <span style="font-size: 12px; color: #16a34a; font-weight: 600; background: #f0fdf4; padding: 4px 10px; border-radius: 12px; border: 1px solid #bbf7d0;">Real-Time Sync</span>
                </div>

                <!-- Annual CTC Input & Slider -->
                <div style="margin-bottom: 20px;">
                    <div style="display: flex; justify-content: space-between; align-items: center; font-size: 14px; font-weight: 600; color: #1e293b; margin-bottom: 8px;">
                        <span>Annual Cost to Company (CTC)</span>
                        <span id="ctc-val-badge" style="color: #2563eb; font-size: 15px; font-weight: 700; background: #eff6ff; padding: 3px 10px; border-radius: 8px; border: 1px solid #bfdbfe;">&#8377;12,00,000 / yr</span>
                    </div>
                    <div style="position: relative; margin-bottom: 10px;">
                        <span style="position: absolute; left: 14px; top: 12px; font-size: 17px; font-weight: 700; color: #64748b;">&#8377;</span>
                        <input type="number" id="tj-ctc" value="1200000" min="100000" max="10000000" step="25000" style="width: 100%; padding: 12px 14px 12px 36px; border: 2px solid #cbd5e1; border-radius: 10px; font-size: 16px; font-weight: 700; color: #0f172a; outline: none; box-sizing: border-box;" oninput="window.tjHandleInput(this.value);" />
                    </div>
                    <input type="range" id="tj-ctc-slider" min="100000" max="10000000" step="25000" value="1200000" style="width: 100%; height: 6px; border-radius: 6px; accent-color: #2563eb; cursor: pointer; margin-bottom: 12px; box-sizing: border-box;" oninput="window.tjHandleSlider(this.value);" />
                    
                    <!-- Quick CTC Presets -->
                    <div style="display: flex; flex-wrap: wrap; gap: 6px;">
                        <button type="button" onclick="window.tjSetCTC(350000)" style="padding: 6px 10px; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 12px; font-weight: 600; color: #334155; cursor: pointer;">3.5 LPA</button>
                        <button type="button" onclick="window.tjSetCTC(650000)" style="padding: 6px 10px; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 12px; font-weight: 600; color: #334155; cursor: pointer;">6.5 LPA</button>
                        <button type="button" onclick="window.tjSetCTC(775000)" style="padding: 6px 10px; background: #eff6ff; border: 1px solid #93c5fd; border-radius: 6px; font-size: 12px; font-weight: 700; color: #1d4ed8; cursor: pointer;">7.75 LPA (Zero Tax)</button>
                        <button type="button" onclick="window.tjSetCTC(1000000)" style="padding: 6px 10px; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 12px; font-weight: 600; color: #334155; cursor: pointer;">10 LPA</button>
                        <button type="button" onclick="window.tjSetCTC(1200000)" style="padding: 6px 10px; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 12px; font-weight: 600; color: #334155; cursor: pointer;">12 LPA</button>
                        <button type="button" onclick="window.tjSetCTC(1500000)" style="padding: 6px 10px; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 12px; font-weight: 600; color: #334155; cursor: pointer;">15 LPA</button>
                        <button type="button" onclick="window.tjSetCTC(2500000)" style="padding: 6px 10px; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 12px; font-weight: 600; color: #334155; cursor: pointer;">25 LPA</button>
                        <button type="button" onclick="window.tjSetCTC(5000000)" style="padding: 6px 10px; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 12px; font-weight: 600; color: #334155; cursor: pointer;">50 LPA</button>
                    </div>
                </div>

                <!-- Annual Bonus / Variable Pay -->
                <div style="margin-bottom: 20px;">
                    <label style="display: flex; justify-content: space-between; font-size: 13.5px; font-weight: 600; color: #1e293b; margin-bottom: 6px;">
                        <span>Annual Performance Bonus / Variable Pay</span>
                        <span style="font-size: 11.5px; color: #475569;">(Paid annually, excluded from monthly cash)</span>
                    </label>
                    <div style="position: relative;">
                        <span style="position: absolute; left: 14px; top: 12px; font-size: 16px; font-weight: 700; color: #64748b;">&#8377;</span>
                        <input type="number" id="tj-bonus" value="0" min="0" step="10000" style="width: 100%; padding: 12px 14px 12px 36px; border: 2px solid #cbd5e1; border-radius: 10px; font-size: 15px; font-weight: 600; color: #0f172a; outline: none; box-sizing: border-box;" oninput="window.tjCalc();" />
                    </div>
                </div>

                <!-- City Selection for Professional Tax -->
                <div style="margin-bottom: 20px;">
                    <label style="display: block; font-size: 13.5px; font-weight: 600; color: #1e293b; margin-bottom: 6px;">Work Location &amp; State Professional Tax</label>
                    <select id="tj-city" style="width: 100%; padding: 12px 14px; border: 2px solid #cbd5e1; border-radius: 10px; font-size: 14px; font-weight: 600; color: #0f172a; background: #ffffff; cursor: pointer; box-sizing: border-box;" onchange="window.tjCalc();">
                        <option value="bangalore" selected>Bengaluru / Karnataka (&#8377;200/mo PT)</option>
                        <option value="hyderabad">Hyderabad / Telangana (&#8377;200/mo PT)</option>
                        <option value="pune">Pune / Mumbai / Maharashtra (&#8377;200/mo PT)</option>
                        <option value="ncr">Delhi / Noida / Gurgaon (NCR) (&#8377;0 - No PT)</option>
                        <option value="chennai">Chennai / Tamil Nadu (&#8377;208/mo PT)</option>
                        <option value="kolkata">Kolkata / West Bengal (&#8377;200/mo PT)</option>
                    </select>
                </div>

                <!-- Tax Regime Selector -->
                <div style="margin-bottom: 20px;">
                    <label style="display: block; font-size: 13.5px; font-weight: 600; color: #1e293b; margin-bottom: 8px;">Income Tax Regime</label>
                    <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 10px;">
                        <div id="regime-new-btn" onclick="window.tjSetRegime('new')" style="border: 2px solid #2563eb; background: #eff6ff; border-radius: 10px; padding: 12px; text-align: center; cursor: pointer; transition: all 0.2s;">
                            <div style="font-weight: 700; font-size: 14px; color: #2563eb;">New Regime (Default)</div>
                            <div style="font-size: 11.5px; color: #475569; margin-top: 2px;">&#8377;75K Std Deduction + 87A</div>
                        </div>
                        <div id="regime-old-btn" onclick="window.tjSetRegime('old')" style="border: 2px solid #e2e8f0; background: #ffffff; border-radius: 10px; padding: 12px; text-align: center; cursor: pointer; transition: all 0.2s;">
                            <div style="font-weight: 700; font-size: 14px; color: #64748b;">Old Regime</div>
                            <div style="font-size: 11.5px; color: #94a3b8; margin-top: 2px;">80C + 80D + HRA Deductions</div>
                        </div>
                    </div>
                </div>

                <!-- Old Regime Exemptions (Collapsible) -->
                <div id="old-regime-inputs" style="display: none; background: #f8fafc; border: 1.5px solid #e2e8f0; border-radius: 12px; padding: 16px; margin-bottom: 20px;">
                    <div style="font-weight: 700; font-size: 13px; color: #1e293b; margin-bottom: 10px;">Old Regime Tax Exemptions:</div>
                    <div style="margin-bottom: 10px;">
                        <label style="font-size: 12px; font-weight: 600; color: #475569;">Section 80C (PPF, ELSS, EPF - Max &#8377;1.5L):</label>
                        <input type="number" id="tj-80c" value="150000" max="150000" style="width: 100%; padding: 8px 12px; border: 1.5px solid #cbd5e1; border-radius: 8px; font-size: 14px; box-sizing: border-box;" oninput="window.tjCalc();" />
                    </div>
                    <div style="margin-bottom: 10px;">
                        <label style="font-size: 12px; font-weight: 600; color: #475569;">Section 80D (Health Insurance - Max &#8377;25K):</label>
                        <input type="number" id="tj-80d" value="25000" style="width: 100%; padding: 8px 12px; border: 1.5px solid #cbd5e1; border-radius: 8px; font-size: 14px; box-sizing: border-box;" oninput="window.tjCalc();" />
                    </div>
                    <div>
                        <label style="font-size: 12px; font-weight: 600; color: #475569;">Annual HRA Exemption Claimed:</label>
                        <input type="number" id="tj-hra-exempt" value="0" style="width: 100%; padding: 8px 12px; border: 1.5px solid #cbd5e1; border-radius: 8px; font-size: 14px; box-sizing: border-box;" oninput="window.tjCalc();" />
                    </div>
                </div>

                <!-- Employer PF Deduction Choice -->
                <div>
                    <label style="display: block; font-size: 13.5px; font-weight: 600; color: #1e293b; margin-bottom: 6px;">EPF Contribution Cap</label>
                    <select id="tj-epf-model" style="width: 100%; padding: 12px 14px; border: 2px solid #cbd5e1; border-radius: 10px; font-size: 14px; font-weight: 600; color: #0f172a; background: #ffffff; cursor: pointer; box-sizing: border-box;" onchange="window.tjCalc();">
                        <option value="actual" selected>Full 12% of Basic (Standard Indian Tech Policy)</option>
                        <option value="capped">Capped at Statutory &#8377;1,800/mo (&#8377;15,000 ceiling)</option>
                    </select>
                </div>
            </div>

            <!-- Right Column: Interactive Results & Dual Breakdown Views -->
            <div style="display: flex; flex-direction: column; gap: 20px;">
                
                <!-- Hero Take-Home Result Card -->
                <div style="background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%); border-radius: 18px; padding: 32px 28px; color: #ffffff; box-shadow: 0 10px 30px rgba(15,23,42,0.15); position: relative; overflow: hidden;">
                    <div style="position: absolute; right: -20px; top: -20px; width: 140px; height: 140px; background: rgba(37,99,235,0.15); border-radius: 50%; pointer-events: none;"></div>
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px;">
                        <span style="font-size: 13px; text-transform: uppercase; letter-spacing: 1px; color: #94a3b8; font-weight: 700;">Net Monthly In-Hand Cash</span>
                        <span id="badge-regime-active" style="background: rgba(37,99,235,0.4); color: #93c5fd; font-size: 12px; font-weight: 700; padding: 4px 10px; border-radius: 12px; border: 1px solid rgba(147,197,253,0.3);">New Regime (FY 26-27)</span>
                    </div>
                    <div id="res-monthly" style="font-size: clamp(34px, 5vw, 44px); font-weight: 900; color: #ffffff; letter-spacing: -0.03em; margin-bottom: 4px;">&#8377;83,367 / mo</div>
                    <div id="res-annual" style="font-size: 14.5px; color: #cbd5e1; font-weight: 500; margin-bottom: 22px;">Annual Take-Home: &#8377;10,00,404 / yr</div>
                    
                    <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 14px; border-top: 1px solid rgba(255,255,255,0.15); padding-top: 18px;">
                        <div>
                            <div style="font-size: 12px; color: #94a3b8;">Total Deductions / mo:</div>
                            <div id="res-total-deductions" style="font-size: 17px; font-weight: 700; color: #f87171; margin-top: 2px;">-&#8377;9,910 / mo</div>
                        </div>
                        <div>
                            <div style="font-size: 12px; color: #94a3b8;">Income Tax (TDS) / yr:</div>
                            <div id="res-annual-tax" style="font-size: 17px; font-weight: 700; color: #fbbf24; margin-top: 2px;">&#8377;58,920 / yr</div>
                        </div>
                    </div>
                </div>

                <!-- Regime Comparison Insight Box -->
                <div id="res-regime-alert" style="background: #f0fdf4; border: 1.5px solid #86efac; border-radius: 12px; padding: 14px 18px; font-size: 13.5px; color: #166534; display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 8px;">
                    <div>✨ You save <strong style="color: #15803d;">&#8377;24,800</strong> per year under the <strong>New Tax Regime</strong>!</div>
                    <span style="font-size: 12px; background: #dcfce7; padding: 3px 8px; border-radius: 6px; color: #166534; font-weight: 700;">Recommended</span>
                </div>

                <!-- Dual View Selector: Detailed Table vs Official Corporate Pay Slip -->
                <div style="background: #ffffff; border: 2px solid #e2e8f0; border-radius: 18px; padding: 24px; box-shadow: 0 4px 20px rgba(0,0,0,0.03);">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px;">
                        <span style="font-size: 15px; font-weight: 700; color: #0f172a;">Compensation Breakdown</span>
                        <div style="display: flex; gap: 6px;">
                            <button type="button" id="btn-view-summary" onclick="window.tjSetBreakdownView('summary')" style="padding: 6px 12px; border-radius: 6px; font-size: 12px; font-weight: 700; border: 1px solid #2563eb; background: #eff6ff; color: #2563eb; cursor: pointer;">Summary Table</button>
                            <button type="button" id="btn-view-payslip" onclick="window.tjSetBreakdownView('payslip')" style="padding: 6px 12px; border-radius: 6px; font-size: 12px; font-weight: 700; border: 1px solid #cbd5e1; background: #ffffff; color: #475569; cursor: pointer;">Corporate Pay Slip</button>
                        </div>
                    </div>

                    <!-- VIEW 1: Summary Table -->
                    <div id="view-summary" style="display: block;">
                        <div style="display: flex; flex-direction: column; gap: 10px; font-size: 14px;">
                            <div style="display: flex; justify-content: space-between; padding-bottom: 8px; border-bottom: 1px dashed #e2e8f0;">
                                <span style="color: #475569;">Basic Salary (40% of CTC):</span>
                                <strong id="res-basic" style="color: #0f172a;">&#8377;40,000</strong>
                            </div>
                            <div style="display: flex; justify-content: space-between; padding-bottom: 8px; border-bottom: 1px dashed #e2e8f0;">
                                <span style="color: #475569;">House Rent Allowance (HRA 50%):</span>
                                <strong id="res-hra" style="color: #0f172a;">&#8377;20,000</strong>
                            </div>
                            <div style="display: flex; justify-content: space-between; padding-bottom: 8px; border-bottom: 1px dashed #e2e8f0;">
                                <span style="color: #475569;">Special &amp; Other Allowances:</span>
                                <strong id="res-special" style="color: #0f172a;">&#8377;33,277</strong>
                            </div>
                            <div style="display: flex; justify-content: space-between; padding-bottom: 8px; border-bottom: 1.5px solid #cbd5e1;">
                                <strong style="color: #1e293b;">Gross Monthly Salary:</strong>
                                <strong id="res-gross" style="color: #1e293b;">&#8377;93,277</strong>
                            </div>
                            <div style="display: flex; justify-content: space-between; padding-bottom: 8px; border-bottom: 1px dashed #e2e8f0;">
                                <span style="color: #dc2626;">Employee PF (12% of Basic):</span>
                                <strong id="res-epf" style="color: #dc2626;">-&#8377;4,800</strong>
                            </div>
                            <div style="display: flex; justify-content: space-between; padding-bottom: 8px; border-bottom: 1px dashed #e2e8f0;">
                                <span style="color: #dc2626;">Income Tax (TDS under Sec 115BAC):</span>
                                <strong id="res-tax-monthly" style="color: #dc2626;">-&#8377;4,910</strong>
                            </div>
                            <div style="display: flex; justify-content: space-between; padding-bottom: 8px; border-bottom: 1.5px solid #cbd5e1;">
                                <span style="color: #dc2626;">Professional Tax (State PT):</span>
                                <strong id="res-pt" style="color: #dc2626;">-&#8377;200</strong>
                            </div>
                            <div style="display: flex; justify-content: space-between; padding: 10px; background: #eff6ff; border-radius: 8px; border: 1px solid #bfdbfe;">
                                <strong style="color: #1e40af; font-size: 15px;">Net In-Hand Deposited:</strong>
                                <strong id="res-net-final" style="color: #1d4ed8; font-size: 16px;">&#8377;83,367 / mo</strong>
                            </div>
                        </div>
                    </div>

                    <!-- VIEW 2: Authentic Corporate Pay Slip View -->
                    <div id="view-payslip" style="display: none; background: #f8fafc; border: 1.5px solid #cbd5e1; border-radius: 12px; padding: 20px;">
                        <div style="text-align: center; border-bottom: 2px solid #0f172a; padding-bottom: 12px; margin-bottom: 16px;">
                            <div style="font-weight: 800; font-size: 16px; color: #0f172a; text-transform: uppercase; letter-spacing: 1px;">Tech Enterprise Corp India Pvt Ltd</div>
                            <div style="font-size: 12px; color: #475569;">Monthly Salary Slip &bull; Confidential &bull; Form 16 Compatible</div>
                        </div>

                        <div class="tj360-payslip-grid" style="display: grid; grid-template-columns: 1fr 1fr; gap: 16px; font-size: 13.5px;">
                            <!-- Earnings Column -->
                            <div style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 14px;">
                                <div style="font-weight: 700; color: #166534; border-bottom: 1px solid #e2e8f0; padding-bottom: 6px; margin-bottom: 8px;">EARNINGS (&#8377;)</div>
                                <div style="display: flex; justify-content: space-between; margin-bottom: 6px;"><span>Basic Salary:</span><strong id="ps-basic">&#8377;40,000</strong></div>
                                <div style="display: flex; justify-content: space-between; margin-bottom: 6px;"><span>HRA Allowance:</span><strong id="ps-hra">&#8377;20,000</strong></div>
                                <div style="display: flex; justify-content: space-between; margin-bottom: 6px;"><span>Special Allowance:</span><strong id="ps-special">&#8377;33,277</strong></div>
                                <div style="display: flex; justify-content: space-between; border-top: 1px solid #cbd5e1; padding-top: 6px; font-weight: 700; color: #0f172a;"><span>Total Gross:</span><strong id="ps-gross">&#8377;93,277</strong></div>
                            </div>

                            <!-- Deductions Column -->
                            <div style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 14px;">
                                <div style="font-weight: 700; color: #991b1b; border-bottom: 1px solid #e2e8f0; padding-bottom: 6px; margin-bottom: 8px;">DEDUCTIONS (&#8377;)</div>
                                <div style="display: flex; justify-content: space-between; margin-bottom: 6px;"><span>Provident Fund (EPF):</span><strong id="ps-epf">&#8377;4,800</strong></div>
                                <div style="display: flex; justify-content: space-between; margin-bottom: 6px;"><span>Professional Tax:</span><strong id="ps-pt">&#8377;200</strong></div>
                                <div style="display: flex; justify-content: space-between; margin-bottom: 6px;"><span>Income Tax (TDS):</span><strong id="ps-tax">&#8377;4,910</strong></div>
                                <div style="display: flex; justify-content: space-between; border-top: 1px solid #cbd5e1; padding-top: 6px; font-weight: 700; color: #dc2626;"><span>Total Deductions:</span><strong id="ps-deductions">&#8377;9,910</strong></div>
                            </div>
                        </div>

                        <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 16px; padding: 12px 16px; background: #eff6ff; border: 1px solid #93c5fd; border-radius: 8px;">
                            <span style="font-weight: 700; font-size: 14px; color: #1e3a8a;">NET SALARY PAYABLE:</span>
                            <strong id="ps-net" style="font-size: 18px; color: #1d4ed8; font-weight: 900;">&#8377;83,367</strong>
                        </div>

                        <div style="text-align: center; margin-top: 14px;">
                            <button type="button" onclick="window.tjPrintPaySlip()" style="padding: 8px 16px; border-radius: 6px; font-size: 13px; font-weight: 700; background: #0f172a; color: #ffffff; border: none; cursor: pointer;">Print / Save PDF</button>
                        </div>
                    </div>

                    <!-- Action Bar -->
                    <div style="display: flex; gap: 10px; margin-top: 16px; flex-wrap: wrap;">
                        <button type="button" onclick="window.tjCopySalarySummary()" style="flex: 1 1 180px; padding: 10px 16px; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 8px; font-size: 13px; font-weight: 700; color: #334155; cursor: pointer;">Copy Breakdown</button>
                        <a id="btn-share-wa" href="https://api.whatsapp.com/send?text=" target="_blank" rel="noopener" style="flex: 1 1 180px; padding: 10px 16px; background: #16a34a; color: #ffffff !important; border-radius: 8px; font-size: 13px; font-weight: 700; text-decoration: none; text-align: center; display: inline-flex; align-items: center; justify-content: center; gap: 6px;">Share on WhatsApp</a>
                    </div>
                </div>

            </div>
        </div>

        <!-- City Cost of Living & Net Monthly Savings Estimator -->
        <div style="background: #ffffff; border: 2px solid #e2e8f0; border-radius: 18px; padding: 28px; margin-bottom: 32px; box-shadow: 0 4px 20px rgba(0,0,0,0.02);">
            <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; margin-bottom: 20px; border-bottom: 2px solid #f1f5f9; padding-bottom: 14px;">
                <div>
                    <h3 style="margin: 0 0 4px; font-size: 20px; font-weight: 800; color: #0f172a;">City Cost of Living &amp; Net Savings Estimator</h3>
                    <p style="margin: 0; font-size: 14px; color: #475569;">See how much cash surplus you actually save every month after average city rent and living expenses.</p>
                </div>
                <div style="display: flex; gap: 10px; align-items: center;">
                    <label style="font-size: 13.5px; font-weight: 600; color: #334155;">Target Tech City:</label>
                    <select id="col-city" style="padding: 8px 14px; border: 1.5px solid #cbd5e1; border-radius: 8px; font-weight: 600; color: #0f172a; font-size: 14px; background: #f8fafc;" onchange="window.tjCalcCitySavings();">
                        <option value="bengaluru" selected>Bengaluru (Indiranagar/Whitefield)</option>
                        <option value="hyderabad">Hyderabad (Hitec City/Gachibowli)</option>
                        <option value="pune">Pune (Hinjewadi/Kharadi)</option>
                        <option value="gurgaon">Gurgaon / Delhi NCR (Cyber Hub/Noida)</option>
                        <option value="mumbai">Mumbai (Powai/BKC)</option>
                        <option value="remote">Remote / Tier-2 City</option>
                    </select>
                </div>
            </div>

            <div class="tj360-col-grid" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; text-align: center;">
                <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 12px; padding: 18px 14px;">
                    <div style="font-size: 12.5px; color: #475569; font-weight: 600; text-transform: uppercase;">Net Monthly In-Hand</div>
                    <div id="col-inhand" style="font-size: 22px; font-weight: 800; color: #2563eb; margin-top: 4px;">&#8377;83,367</div>
                </div>
                <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 12px; padding: 18px 14px;">
                    <div style="font-size: 12.5px; color: #475569; font-weight: 600; text-transform: uppercase;">Avg Rent (1BHK/Sharing)</div>
                    <div id="col-rent" style="font-size: 22px; font-weight: 800; color: #dc2626; margin-top: 4px;">-&#8377;22,000</div>
                </div>
                <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 12px; padding: 18px 14px;">
                    <div style="font-size: 12.5px; color: #475569; font-weight: 600; text-transform: uppercase;">Food, Commute &amp; Bills</div>
                    <div id="col-bills" style="font-size: 22px; font-weight: 800; color: #dc2626; margin-top: 4px;">-&#8377;15,000</div>
                </div>
                <div style="background: #f0fdf4; border: 1.5px solid #86efac; border-radius: 12px; padding: 18px 14px;">
                    <div style="font-size: 12.5px; color: #166534; font-weight: 700; text-transform: uppercase;">Estimated Monthly Savings</div>
                    <div id="col-savings" style="font-size: 24px; font-weight: 900; color: #15803d; margin-top: 4px;">&#8377;46,367 / mo</div>
                </div>
            </div>
        </div>

    </div>

    <!-- TAB 2: JOB OFFER HIKE & SWITCH COMPARATOR -->
    <div id="tab-pane-hike" style="display: {hike_pane_display};">
        <div class="tj360-calc-card" style="background: #ffffff; border: 2px solid #e2e8f0; border-radius: 18px; padding: 32px 28px; margin-bottom: 32px; box-shadow: 0 4px 20px rgba(0,0,0,0.03);">
            <h2 style="margin: 0 0 10px; font-size: 24px; font-weight: 800; color: #0f172a;">Tech Job Offer &amp; CTC Hike Negotiation Suite</h2>
            <p style="margin: 0 0 24px; font-size: 15px; color: #475569;">Compare your current compensation against a new offer to see the actual post-tax monthly in-hand increase.</p>

            <div class="tj360-calc-grid" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 300px), 1fr)); gap: 28px; margin-bottom: 28px;">
                <!-- Current CTC -->
                <div>
                    <label style="display: block; font-size: 14px; font-weight: 700; color: #1e293b; margin-bottom: 6px;">Current Annual CTC:</label>
                    <div style="position: relative; margin-bottom: 10px;">
                        <span style="position: absolute; left: 14px; top: 12px; font-size: 16px; font-weight: 700; color: #64748b;">&#8377;</span>
                        <input type="number" id="hike-current-ctc" value="1000000" step="50000" style="width: 100%; padding: 12px 14px 12px 36px; border: 2px solid #cbd5e1; border-radius: 10px; font-size: 16px; font-weight: 700; color: #0f172a; outline: none; box-sizing: border-box;" oninput="window.tjCalcHikeSuite();" />
                    </div>
                    <div style="font-size: 13px; color: #475569;">Current In-Hand: <strong id="hike-current-inhand" style="color: #0f172a;">&#8377;70,430/mo</strong></div>
                </div>

                <!-- Expected Hike Slider -->
                <div>
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
                        <label style="font-size: 14px; font-weight: 700; color: #1e293b;">Offered / Target Hike:</label>
                        <span id="hike-percent-badge" style="background: #eff6ff; color: #2563eb; padding: 2px 10px; border-radius: 6px; font-weight: 800; font-size: 15px;">35% Hike</span>
                    </div>
                    <input type="range" id="hike-slider" min="10" max="150" step="5" value="35" style="width: 100%; height: 6px; accent-color: #2563eb; cursor: pointer; margin-bottom: 12px; box-sizing: border-box;" oninput="document.getElementById('hike-percent-badge').innerText = this.value + '% Hike'; window.tjCalcHikeSuite();" />
                    <div style="display: flex; gap: 6px;">
                        <button type="button" onclick="window.tjSetQuickHike(20)" style="flex: 1; padding: 6px; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 12px; font-weight: 600; cursor: pointer;">20%</button>
                        <button type="button" onclick="window.tjSetQuickHike(35)" style="flex: 1; padding: 6px; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 12px; font-weight: 600; cursor: pointer;">35%</button>
                        <button type="button" onclick="window.tjSetQuickHike(50)" style="flex: 1; padding: 6px; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 12px; font-weight: 600; cursor: pointer;">50%</button>
                        <button type="button" onclick="window.tjSetQuickHike(100)" style="flex: 1; padding: 6px; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 12px; font-weight: 600; cursor: pointer;">100%</button>
                    </div>
                </div>
            </div>

            <!-- Hike Results Summary -->
            <div style="background: #f8fafc; border: 1.5px solid #e2e8f0; border-radius: 14px; padding: 24px; display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 16px; text-align: center;">
                <div>
                    <div style="font-size: 12.5px; color: #475569; font-weight: 600; text-transform: uppercase;">New Annual CTC</div>
                    <div id="hike-res-new-ctc" style="font-size: 24px; font-weight: 900; color: #0f172a; margin-top: 4px;">&#8377;13,50,000</div>
                </div>
                <div>
                    <div style="font-size: 12.5px; color: #475569; font-weight: 600; text-transform: uppercase;">New Monthly In-Hand</div>
                    <div id="hike-res-new-inhand" style="font-size: 24px; font-weight: 900; color: #2563eb; margin-top: 4px;">&#8377;92,339 / mo</div>
                </div>
                <div style="background: #f0fdf4; border: 1.5px solid #86efac; border-radius: 10px; padding: 10px;">
                    <div style="font-size: 12.5px; color: #166534; font-weight: 700; text-transform: uppercase;">Monthly Cash Gain</div>
                    <div id="hike-res-gain" style="font-size: 24px; font-weight: 900; color: #15803d; margin-top: 4px;">+&#8377;21,909 / mo</div>
                </div>
            </div>

            <!-- Offer Evaluation Verdict -->
            <div id="hike-verdict" style="margin-top: 20px; padding: 14px 18px; border-radius: 10px; background: #eff6ff; border: 1px solid #bfdbfe; font-size: 14.5px; color: #1e40af; font-weight: 600;">
                💡 <strong>Offer Verdict:</strong> Solid 35% growth! You take home an additional <strong>&#8377;2,62,908 clean cash</strong> every year post-tax.
            </div>
        </div>
    </div>

    <!-- AD SLOT 2: MID LEADERBOARD (Symmetrically Centered Between Tool and Reference Tables) -->
    <div class="tj360-calc-ad-slot tj360-ad-mid">
        <span class="tj360-ad-label">Advertisement</span>
        <ins class="adsbygoogle"
             style="display:block"
             data-ad-client="ca-pub-8459363476525914"
             data-ad-format="auto"
             data-full-width-responsive="true"></ins>
        <script>(adsbygoogle = window.adsbygoogle || []).push({{}});</script>
    </div>

    <!-- Official FY 2025–26 / FY 2026–27 Tax Slabs Reference Table -->
    <div style="background: #ffffff; border: 2px solid #e2e8f0; border-radius: 18px; padding: 32px 28px; margin-bottom: 32px; box-shadow: 0 4px 20px rgba(0,0,0,0.02);">
        <h3 style="margin: 0 0 14px 0; font-size: 22px; font-weight: 800; color: #0f172a;">Official Income Tax Slabs Comparison (Section 115BAC)</h3>
        <p style="color: #475569; font-size: 14.5px; line-height: 1.6; margin-bottom: 18px;">Under the revised New Tax Regime, salaried employees receive an increased <strong>Standard Deduction of &#8377;75,000</strong> (Section 16(ia)). Combined with the <strong>Section 87A rebate</strong>, anyone with a gross salary up to <strong>&#8377;7.75 LPA pays zero income tax</strong>.</p>

        <div style="overflow-x: auto;">
            <table style="width: 100%; border-collapse: collapse; text-align: left; font-size: 14px; margin-bottom: 18px;">
                <thead>
                    <tr style="background: #f1f5f9; color: #1e293b; border-bottom: 2px solid #cbd5e1;">
                        <th style="padding: 12px 16px; font-weight: 700;">Taxable Income Range</th>
                        <th style="padding: 12px 16px; font-weight: 700; color: #2563eb;">New Tax Regime Slabs</th>
                        <th style="padding: 12px 16px; font-weight: 700; color: #64748b;">Old Tax Regime Slabs</th>
                    </tr>
                </thead>
                <tbody>
                    <tr style="border-bottom: 1px solid #e2e8f0;">
                        <td style="padding: 11px 16px; font-weight: 600;">&#8377;0 to &#8377;3,00,000</td>
                        <td style="padding: 11px 16px; color: #16a34a; font-weight: 700;">Nil (0%)</td>
                        <td style="padding: 11px 16px;">Nil (Up to &#8377;2.5L)</td>
                    </tr>
                    <tr style="border-bottom: 1px solid #e2e8f0; background: #f8fafc;">
                        <td style="padding: 11px 16px; font-weight: 600;">&#8377;3,00,001 to &#8377;7,00,000</td>
                        <td style="padding: 11px 16px; font-weight: 600; color: #16a34a;">5% (Full Rebate under 87A)</td>
                        <td style="padding: 11px 16px;">5% (&#8377;2.5L &ndash; &#8377;5L)</td>
                    </tr>
                    <tr style="border-bottom: 1px solid #e2e8f0;">
                        <td style="padding: 11px 16px; font-weight: 600;">&#8377;7,00,001 to &#8377;10,00,000</td>
                        <td style="padding: 11px 16px; font-weight: 600;">10%</td>
                        <td style="padding: 11px 16px;">20% (&#8377;5L &ndash; &#8377;10L)</td>
                    </tr>
                    <tr style="border-bottom: 1px solid #e2e8f0; background: #f8fafc;">
                        <td style="padding: 11px 16px; font-weight: 600;">&#8377;10,00,001 to &#8377;12,00,000</td>
                        <td style="padding: 11px 16px; font-weight: 600;">15%</td>
                        <td style="padding: 11px 16px;">30% (Above &#8377;10L)</td>
                    </tr>
                    <tr style="border-bottom: 1px solid #e2e8f0;">
                        <td style="padding: 11px 16px; font-weight: 600;">&#8377;12,00,001 to &#8377;15,00,000</td>
                        <td style="padding: 11px 16px; font-weight: 600;">20%</td>
                        <td style="padding: 11px 16px;">30%</td>
                    </tr>
                    <tr>
                        <td style="padding: 11px 16px; font-weight: 600;">Above &#8377;15,00,000</td>
                        <td style="padding: 11px 16px; font-weight: 700; color: #dc2626;">30%</td>
                        <td style="padding: 11px 16px; font-weight: 700; color: #dc2626;">30%</td>
                    </tr>
                </tbody>
            </table>
        </div>
        <div style="font-size: 13px; color: #475569; font-style: italic;">* Note: A 4% Health and Education Cess is levied on total calculated income tax. Surcharge applies on taxable income exceeding &#8377;50 Lakhs.</div>
    </div>

    <!-- AD SLOT 3: BOTTOM LEADERBOARD (Symmetrically Centered Pre-FAQ Banner) -->
    <div class="tj360-calc-ad-slot tj360-ad-bottom">
        <span class="tj360-ad-label">Advertisement</span>
        <ins class="adsbygoogle"
             style="display:block"
             data-ad-client="ca-pub-8459363476525914"
             data-ad-format="auto"
             data-full-width-responsive="true"></ins>
        <script>(adsbygoogle = window.adsbygoogle || []).push({{}});</script>
    </div>

    <!-- SEO FAQ Accordion Section for Organic Search -->
    <div style="background: #ffffff; border: 2px solid #e2e8f0; border-radius: 18px; padding: 32px 28px; margin-bottom: 32px; box-shadow: 0 4px 20px rgba(0,0,0,0.02);">
        <h3 style="margin: 0 0 16px 0; font-size: 22px; font-weight: 800; color: #0f172a;">Frequently Asked Questions: Salary &amp; Tax Slabs</h3>
        <div style="display: flex; flex-direction: column; gap: 14px;">
            <details style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; padding: 14px 18px; cursor: pointer;">
                <summary style="font-weight: 700; font-size: 15px; color: #1e293b;">What is the difference between CTC and In-Hand Salary?</summary>
                <p style="margin: 10px 0 0; font-size: 14px; color: #475569; line-height: 1.6;">Cost to Company (CTC) represents the total annual financial expense an employer incurs for an employee, including retiral benefits such as Employer EPF contribution (12% of basic) and Gratuity accrual (4.81% of basic). In-hand or take-home salary is the actual net cash transferred to your bank account every month after deducting Employee EPF, Professional Tax, and Income Tax (TDS).</p>
            </details>
            <details style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; padding: 14px 18px; cursor: pointer;">
                <summary style="font-weight: 700; font-size: 15px; color: #1e293b;">Why is gross salary up to &#8377;7.75 Lakhs completely tax-free under New Tax Regime?</summary>
                <p style="margin: 10px 0 0; font-size: 14px; color: #475569; line-height: 1.6;">Under the revised Section 115BAC New Tax Regime, salaried individuals receive an increased flat Standard Deduction of &#8377;75,000 under Section 16(ia). Subtracting &#8377;75,000 from a gross annual salary of &#8377;7,75,000 reduces your taxable income to exactly &#8377;7,00,000. Under Section 87A, taxable income up to &#8377;7,00,000 receives a 100% tax rebate (up to &#8377;25,000), resulting in zero net income tax liability.</p>
            </details>
            <details style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; padding: 14px 18px; cursor: pointer;">
                <summary style="font-weight: 700; font-size: 15px; color: #1e293b;">Is Gratuity deducted from my monthly salary?</summary>
                <p style="margin: 10px 0 0; font-size: 14px; color: #475569; line-height: 1.6;">No, Gratuity is not a monthly salary deduction from your gross pay. It is an employer component included within your overall CTC structure, calculated as (Basic / 12) &times; (15 / 26), roughly 4.81% of your basic pay. It is only disbursed to you when you complete at least 5 continuous years of service with the organization.</p>
            </details>
            <details style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; padding: 14px 18px; cursor: pointer;">
                <summary style="font-weight: 700; font-size: 15px; color: #1e293b;">How does EPF contribution impact my in-hand salary?</summary>
                <p style="margin: 10px 0 0; font-size: 14px; color: #475569; line-height: 1.6;">By default, 12% of your monthly Basic Salary is deposited into your Employee Provident Fund (EPF) account as Employee Contribution, which is matched by an equal 12% Employer Contribution. If your employer offers a capped EPF scheme, the contribution is restricted to 12% of &#8377;15,000 (&#8377;1,800/mo), thereby increasing your immediate monthly take-home cash.</p>
            </details>
        </div>
    </div>

</div>

<!-- JSON-LD FAQ Schema for Google Search Rich Results -->
<script type="application/ld+json">
{{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "mainEntity": [
    {{
      "@type": "Question",
      "name": "What is the difference between CTC and In-Hand Salary?",
      "acceptedAnswer": {{
        "@type": "Answer",
        "text": "Cost to Company (CTC) is the total annual cost an employer spends on an employee, including Employer PF and Gratuity. In-hand salary is the actual cash deposited in your bank account each month after statutory deductions and income tax (TDS)."
      }}
    }},
    {{
      "@type": "Question",
      "name": "Why is ₹7.75 Lakhs CTC completely tax-free under New Tax Regime?",
      "acceptedAnswer": {{
        "@type": "Answer",
        "text": "Salaried employees receive a flat ₹75,000 Standard Deduction. Subtracting this from ₹7,75,000 leaves ₹7,00,000 taxable income, which qualifies for a 100% tax rebate under Section 87A, resulting in ₹0 income tax."
      }}
    }},
    {{
      "@type": "Question",
      "name": "Is Gratuity deducted from monthly salary?",
      "acceptedAnswer": {{
        "@type": "Answer",
        "text": "Gratuity is an employer retiral benefit accrued at 4.81% of basic salary. While it is deducted from your CTC to determine monthly gross, it is only payable after completing 5 continuous years of service."
      }}
    }}
  ]
}}
</script>

{calculator_core_js}
<!-- /wp:html -->"""
    return html

# ==============================================================================
# 3. UPGRADE SNIPPET 206 (v7.8.0 - ZERO-WPAUTOP, ZERO-WPTEXTURIZE & PERFECT ADS)
# ==============================================================================
print("=== Step 1: Upgrading Snippet 206 to v7.8.0 ===")
with open("snippet_206_v770.php", "r", encoding="utf-8") as f:
    s_code = f.read()

s_code = s_code.replace("v7.7.0 - Fluid Responsive Desktop & Mobile Typography Engine", "v7.8.0 - Perfect Ad Alignment & Zero-WPAutoP Defense")
s_code = s_code.replace("AD OVERLAP IMMUNITY AND TITLE REFINEMENT ENGINE (v7.7.0)", "PERFECT AD ALIGNMENT & CALCULATOR IMMUNITY SYSTEM (v7.8.0)")

# Replace the ad overlap CSS section with the mathematically-centered ad alignment CSS
old_ad_css = """        /* Outer Ad Containers: Safe Margins, Stacking and Absolute Clearance */
        .google-auto-placed,
        ins.adsbygoogle,
        .adsbygoogle,
        .tj360-ad-slot,
        .code-block {
            clear: both !important;
            display: block !important;
            margin-top: 36px !important;
            margin-bottom: 42px !important;
            margin-left: auto !important;
            margin-right: auto !important;
            position: relative !important;
            z-index: 2 !important;
            max-width: 100% !important;
            text-align: center !important;
        }

        /* CRITICAL RESET: Neutralize inner Google iframe shift.
           NEVER apply margins or relative positioning to Google internal iframes/hosts! */
        div[id^="aswift_"],
        iframe[id^="aswift_"],
        div[id^="google_ads_iframe_"],
        iframe[id^="google_ads_iframe_"] {
            margin: 0 !important;
            padding: 0 !important;
            border: 0 !important;
        }"""

new_ad_css = """        /* Outer Ad Containers: Mathematically Centered via Flexbox with Safe Margins */
        .google-auto-placed,
        ins.adsbygoogle,
        .adsbygoogle,
        .tj360-ad-slot,
        .tj360-calc-ad-slot,
        .code-block {
            clear: both !important;
            display: flex !important;
            flex-direction: column !important;
            align-items: center !important;
            justify-content: center !important;
            margin-top: 28px !important;
            margin-bottom: 32px !important;
            margin-left: auto !important;
            margin-right: auto !important;
            position: relative !important;
            z-index: 2 !important;
            max-width: 100% !important;
            text-align: center !important;
            box-sizing: border-box !important;
        }

        /* Prevent Margin Stacking on Nested Ad Units */
        .google-auto-placed ins.adsbygoogle,
        .tj360-ad-slot ins.adsbygoogle,
        .tj360-calc-ad-slot ins.adsbygoogle,
        .code-block ins.adsbygoogle {
            margin-top: 0 !important;
            margin-bottom: 0 !important;
        }

        /* Perfect Center Alignment for Google AdSense Iframes & Host Elements */
        div[id^="aswift_"],
        iframe[id^="aswift_"],
        div[id^="google_ads_iframe_"],
        iframe[id^="google_ads_iframe_"] {
            margin-left: auto !important;
            margin-right: auto !important;
            display: block !important;
            max-width: 100% !important;
            text-align: center !important;
        }

        /* Curated Calculator Ad Slot Card */
        .tj360-calc-ad-slot {
            background: #f8fafc !important;
            border: 1.5px solid #e2e8f0 !important;
            border-radius: 16px !important;
            padding: 16px 14px 14px !important;
            max-width: 980px !important;
            width: 100% !important;
            margin: 28px auto !important;
            box-shadow: 0 4px 16px rgba(0,0,0,0.02) !important;
        }

        .tj360-calc-ad-slot .tj360-ad-label,
        .tj360-ad-slot .tj360-ad-label {
            display: block !important;
            font-family: var(--tj-font-stack, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif) !important;
            font-size: 11px !important;
            font-weight: 700 !important;
            letter-spacing: 0.08em !important;
            text-transform: uppercase !important;
            color: #94a3b8 !important;
            margin-bottom: 10px !important;
            line-height: 1 !important;
            text-align: center !important;
        }

        .tj360-calc-ad-slot ins.adsbygoogle {
            min-height: 90px !important;
            width: 100% !important;
            max-width: 100% !important;
        }

        /* CALCULATOR IMMUNITY: Never allow Auto Ads to disrupt interactive calculator controls */
        .tj360-calculator-root .tj360-calc-grid > .google-auto-placed,
        .tj360-calculator-root .tj360-calc-card .google-auto-placed,
        .tj360-calculator-root .tj360-col-grid .google-auto-placed,
        .tj360-calculator-root .tj360-payslip-grid .google-auto-placed,
        .tj360-calculator-root .tj360-tabs-box .google-auto-placed,
        .tj360-calculator-root #old-regime-inputs .google-auto-placed,
        .tj360-calculator-root .tj360-calc-hero .google-auto-placed {
            display: none !important;
        }"""

if old_ad_css in s_code:
    s_code = s_code.replace(old_ad_css, new_ad_css)
    print("  [OK] Replaced ad overlap CSS with perfect flex-centered ad alignment CSS.")
else:
    print("  [NOTE] Old ad CSS chunk not found verbatim, appending new ad alignment rules...")
    s_code = s_code.replace(".google-auto-placed,", ".google-auto-placed,\n        .tj360-calc-ad-slot,")

# Replace cleaner filter with wpautop + wptexturize disable + entity healing cleaner
old_cleaner_block = """// 7. CLEANUP CALCULATOR & HUB MARKUP POST-WPAUTOP
add_filter('the_content', 'tj360_clean_calculator_markup', 99);
function tj360_clean_calculator_markup($content) {
    if (is_page() && (strpos($content, 'tj360-calculator-root') !== false || strpos($content, 'tj360-hub-root') !== false)) {
        $content = preg_replace('/<p>\s*<\/p>/', '', $content);
        $content = preg_replace('/<p>\s*(<\/?(?:div|section|table|tr|td|thead|tbody|th|button|ul|li|details|summary|h[1-6]|select|input)[^>]*>)\s*<\/p>/is', '$1', $content);
        $content = preg_replace('/(<\/?(?:button|span)[^>]*>)\s*<br\s*\/?>/is', '$1', $content);
        $content = preg_replace('/<br\s*\/?>\s*(<\/?(?:button|span)[^>]*>)/is', '$1', $content);
    }
    return $content;
}"""

new_cleaner_block = """// 7. PERMANENT WPAUTOP & WPTEXTURIZE DISABLE FOR CALCULATORS (v7.8.0)
add_action('template_redirect', 'tj360_disable_wpautop_on_tools');
function tj360_disable_wpautop_on_tools() {
    if (is_page(array(20489, 19921, 19881, 169714)) || is_page(array('in-hand-salary-calculator', 'salary-calculator', 'tech-salary-calculator', 'salary-tools'))) {
        remove_filter('the_content', 'wpautop');
        remove_filter('the_content', 'wptexturize');
    }
}

add_filter('the_content', 'tj360_clean_calculator_markup', 99);
function tj360_clean_calculator_markup($content) {
    if (is_page(array(20489, 19921, 19881, 169714)) || (is_page() && (strpos($content, 'tj360-calculator-root') !== false || strpos($content, 'tj360-hub-root') !== false))) {
        $content = str_replace(
            array('<p></p>', '<p> </p>', '<p>&nbsp;</p>', '<p><br></p>', '<p><br/></p>', '<p><br /></p>', '&#038;&#038;'),
            array('', '', '', '', '', '', '&&'),
            $content
        );
    }
    return $content;
}"""

if old_cleaner_block in s_code:
    s_code = s_code.replace(old_cleaner_block, new_cleaner_block)
    print("  [OK] Replaced cleaner with disable_wpautop + disable_wptexturize + entity healer.")
elif "tj360_disable_wpautop_on_tools" in s_code:
    print("  [NOTE] tj360_disable_wpautop_on_tools already in s_code, ensuring wptexturize is disabled...")
    s_code = re.sub(
        r'function tj360_disable_wpautop_on_tools\(\)\s*\{[^}]*\}',
        "function tj360_disable_wpautop_on_tools() {\n    if (is_page(array(20489, 19921, 19881, 169714)) || is_page(array('in-hand-salary-calculator', 'salary-calculator', 'tech-salary-calculator', 'salary-tools'))) {\n        remove_filter('the_content', 'wpautop');\n        remove_filter('the_content', 'wptexturize');\n    }\n}",
        s_code
    )
    s_code = re.sub(
        r'function tj360_clean_calculator_markup\(.*?\)\s*\{.*?return \$content;\s*\}',
        "function tj360_clean_calculator_markup($content) {\n    if (is_page(array(20489, 19921, 19881, 169714)) || (is_page() && (strpos($content, 'tj360-calculator-root') !== false || strpos($content, 'tj360-hub-root') !== false))) {\n        $content = str_replace(\n            array('<p></p>', '<p> </p>', '<p>&nbsp;</p>', '<p><br></p>', '<p><br/></p>', '<p><br /></p>', '&#038;&#038;'),\n            array('', '', '', '', '', '', '&&'),\n            $content\n        );\n    }\n    return $content;\n}",
        s_code,
        flags=re.DOTALL
    )

with open("snippet_206_v780_deployed.php", "w", encoding="utf-8") as f:
    f.write(s_code)

snippet_name = "TechJobs360 Elite Growth, Monetization & UX Design System (v7.8.0 - Perfect Ad Alignment & Zero-WPAutoP Defense)"
req_s = urllib.request.Request(
    f"{WP_URL}/wp-json/code-snippets/v1/snippets/206",
    data=json.dumps({"name": snippet_name, "code": s_code, "active": True}).encode("utf-8"),
    headers=headers,
    method="POST"
)

try:
    with urllib.request.urlopen(req_s, timeout=30) as res:
        resp = json.loads(res.read().decode("utf-8"))
        print(f"  [OK] Snippet 206 v7.8.0 deployed! Status: {res.status}, Name: {resp.get('name')}")
except Exception as e:
    print(f"  [ERROR] Deploying snippet 206: {e}")
    sys.exit(1)

# ==============================================================================
# 4. DEPLOY CALCULATOR PAGES TO WORDPRESS
# ==============================================================================
print("\n=== Step 2: Deploying Calculator Pages with Aligned Ads & Working Engine ===")
pages = [
    {"id": 20489, "slug": "in-hand-salary-calculator", "tab": "inhand"},
    {"id": 19921, "slug": "salary-calculator", "tab": "inhand"},
    {"id": 19881, "slug": "tech-salary-calculator", "tab": "hike"}
]

for p in pages:
    pid = p["id"]
    content = generate_calculator_html(p["tab"])
    print(f"  Deploying Page {pid} ({p['slug']})... content length: {len(content)}")
    
    req_p = urllib.request.Request(
        f"{WP_URL}/wp-json/wp/v2/pages/{pid}",
        data=json.dumps({"content": content}).encode("utf-8"),
        headers=headers,
        method="POST"
    )
    with urllib.request.urlopen(req_p, timeout=30) as res:
        res_data = json.loads(res.read().decode("utf-8"))
        print(f"    [OK] Page {pid} deployed! Status: {res.status}, Link: {res_data.get('link')}")
    time.sleep(1)

# ==============================================================================
# 5. PURGE LITESPEED CACHE SITE-WIDE
# ==============================================================================
print("\n=== Step 3: Purging LiteSpeed Cache Site-Wide ===")
purge_code = """
if (function_exists('litespeed_purge_all')) { litespeed_purge_all(); }
if (defined('LSCWP_V')) { do_action('litespeed_purge_all'); }
"""
req1 = urllib.request.Request(
    f"{WP_URL}/wp-json/code-snippets/v1/snippets/314",
    data=json.dumps({"name": "LiteSpeed Cache Purger", "code": purge_code, "active": True}).encode("utf-8"),
    headers=headers,
    method="POST"
)
with urllib.request.urlopen(req1, timeout=15) as res:
    print("  Purge trigger activated:", res.status)

time.sleep(1)

req2 = urllib.request.Request(
    f"{WP_URL}/wp-json/code-snippets/v1/snippets/314",
    data=json.dumps({"active": False}).encode("utf-8"),
    headers=headers,
    method="POST"
)
with urllib.request.urlopen(req2, timeout=15) as res:
    print("  Snippet 314 safely deactivated:", res.status)

print("\n=== Deployment Completed Successfully! ===")
