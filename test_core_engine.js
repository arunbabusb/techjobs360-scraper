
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
            if (num >= min && num <= max) {
                slider.value = num;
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
        if (taxable > 700000 && taxable < 722223) {
            tax = Math.min(tax, taxable - 700000);
        }
        return tax * 1.04; // 4% Health & Education Cess
    };

    window.tjCalculateTaxOld = function(grossAnnual, exemptions) {
        var sec80c = (exemptions && exemptions.sec80c !== undefined) ? exemptions.sec80c : parseFloat(document.getElementById('tj-80c')?.value || 150000);
        var sec80d = (exemptions && exemptions.sec80d !== undefined) ? exemptions.sec80d : parseFloat(document.getElementById('tj-80d')?.value || 25000);
        var hraExempt = (exemptions && exemptions.hraExempt !== undefined) ? exemptions.hraExempt : parseFloat(document.getElementById('tj-hra-exempt')?.value || 0);
        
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
        var ctc = parseFloat(ctcInput?.value) || 1200000;
        var bonus = parseFloat(document.getElementById('tj-bonus')?.value) || 0;
        var city = document.getElementById('tj-city')?.value || 'bangalore';
        var epfModel = document.getElementById('tj-epf-model')?.value || 'actual';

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
        var inHandMonthly = (forcedInHand !== undefined && forcedInHand !== null) 
            ? forcedInHand 
            : (parseFloat(document.getElementById('res-net-final')?.innerText?.replace(/[^0-9]/g, '')) || 83367);
        var city = document.getElementById('col-city')?.value || 'bengaluru';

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
        var currCTC = parseFloat(document.getElementById('hike-current-ctc')?.value) || 1000000;
        var hikePct = parseFloat(document.getElementById('hike-slider')?.value) || 35;
        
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
        var ctc = document.getElementById('ctc-val-badge')?.innerText || '₹12,00,000';
        var inHand = document.getElementById('res-monthly')?.innerText || '₹83,367 / mo';
        var annual = document.getElementById('res-annual')?.innerText || '';
        var txt = 'TechJobs360 Salary Summary:\nAnnual CTC: ' + ctc + '\nMonthly In-Hand: ' + inHand + '\n' + annual + '\nCalculate yours: https://www.techjobs360.com/in-hand-salary-calculator/';
        navigator.clipboard.writeText(txt).then(function() {
            alert("✓ Salary summary copied to clipboard!");
        });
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
