def calculate_tax_new(gross_annual):
    taxable = max(0, gross_annual - 75000)
    if taxable <= 700000:
        return 0.0
    
    tax = 0.0
    if taxable > 1500000:
        tax = 140000 + (taxable - 1500000) * 0.30
    elif taxable > 1200000:
        tax = 80000 + (taxable - 1200000) * 0.20
    elif taxable > 1000000:
        tax = 50000 + (taxable - 1000000) * 0.15
    elif taxable > 700000:
        tax = 20000 + (taxable - 700000) * 0.10
    elif taxable > 300000:
        tax = (taxable - 300000) * 0.05

    # Marginal relief under Section 115BAC
    # Standard tax on 7,00,000 is 0. If taxable is slightly above 7L, tax cannot exceed (taxable - 700000).
    # Normal tax = 20000 + 0.10 * (taxable - 700000).
    # Diff = taxable - 700000. Marginal relief applies if normal tax > (taxable - 700000).
    # 20000 + 0.10 * D > D => 20000 > 0.90 * D => D < 22222.22 => taxable < 722222.22.
    if 700000 < taxable < 722223:
        tax = min(tax, taxable - 700000)

    # 4% health and education cess
    cess = tax * 0.04
    return tax + cess

def compute_payroll(ctc, bonus=0, city='bangalore', epf_model='actual'):
    fixed_ctc = max(0, ctc - bonus)
    basic_annual = fixed_ctc * 0.40
    hra_annual = basic_annual * 0.50

    if epf_model == 'actual':
        employer_pf = basic_annual * 0.12
        employee_pf = basic_annual * 0.12
    else:
        capped_basic = min(basic_annual, 180000)
        employer_pf = capped_basic * 0.12
        employee_pf = capped_basic * 0.12

    gratuity_accrual = (basic_annual / 12) * (15 / 26)
    special_allowance = max(0, fixed_ctc - (basic_annual + hra_annual + employer_pf + gratuity_accrual))
    gross_annual = basic_annual + hra_annual + special_allowance

    pt_monthly = 200
    if city == 'ncr':
        pt_monthly = 0
    elif city == 'chennai':
        pt_monthly = 208
    pt_annual = pt_monthly * 12

    tax_annual = calculate_tax_new(gross_annual)
    in_hand_annual = max(0, gross_annual - (employee_pf + pt_annual + tax_annual))
    in_hand_monthly = in_hand_annual / 12

    return {
        "ctc": ctc,
        "gross_monthly": round(gross_annual / 12),
        "basic_monthly": round(basic_annual / 12),
        "hra_monthly": round(hra_annual / 12),
        "special_monthly": round(special_allowance / 12),
        "epf_monthly": round(employee_pf / 12),
        "tax_monthly": round(tax_annual / 12),
        "pt_monthly": pt_monthly,
        "in_hand_monthly": round(in_hand_monthly),
        "annual_tax": round(tax_annual)
    }

print(f"{'CTC':<12} | {'Gross/mo':<10} | {'EPF/mo':<8} | {'Tax/mo':<8} | {'In-Hand/mo':<12} | {'Annual Tax':<10}")
print("-" * 75)
for ctc in [350000, 650000, 775000, 800000, 1000000, 1200000, 1500000, 2500000, 5000000]:
    r = compute_payroll(ctc)
    print(f"Rs {ctc:<9} | Rs {r['gross_monthly']:<7} | Rs {r['epf_monthly']:<5} | Rs {r['tax_monthly']:<5} | Rs {r['in_hand_monthly']:<9} | Rs {r['annual_tax']:<8}")
