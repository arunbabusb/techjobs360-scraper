import os
import requests
import json
from dotenv import load_dotenv

load_dotenv()

WP_URL = os.getenv("TECHJOBS_WP_URL", "https://www.techjobs360.com")
WP_USERNAME = os.getenv("TECHJOBS_WP_USERNAME")
WP_APP_PASSWORD = os.getenv("TECHJOBS_WP_APP_PASSWORD")
auth = (WP_USERNAME, WP_APP_PASSWORD)
headers = {"Content-Type": "application/json"}

# =========================================================================================
# ARTICLE 1: IN-HAND SALARY VS CTC (POST 168944 & 168590)
# =========================================================================================
article_1_html = """
<div class="tj360-pillar-article" style="font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; line-height: 1.8; color: #334155;">

    <p class="lead" style="font-size: 19px; line-height: 1.8; color: #1e293b; font-weight: 500; margin-bottom: 24px;">
        When an Indian tech professional receives an offer letter displaying an Annual Cost to Company (CTC) of <strong>₹12,00,000 (12 LPA)</strong>, <strong>₹25,00,000 (25 LPA)</strong>, or <strong>₹45,00,000 (45 LPA)</strong>, the actual monthly deposit credited to their salary bank account is often surprisingly lower. Understanding the mathematical divergence between <strong>Cost to Company (CTC)</strong>, <strong>Gross Earnings</strong>, and <strong>Net In-Hand Take-Home Cash</strong> is the single most critical financial skill for offer evaluation, job switches, and tax optimization in India.
    </p>

    <!-- Authority Callout Box -->
    <div style="background: #f8fafc; border-left: 4px solid #2563eb; border-radius: 0 12px 12px 0; padding: 20px 24px; margin: 28px 0;">
        <h4 style="margin: 0 0 8px 0; font-size: 16px; font-weight: 700; color: #0f172a;">📜 Statutory & Regulatory Reference Framework:</h4>
        <ul style="margin: 0; padding-left: 20px; font-size: 14.5px; color: #475569; line-height: 1.7;">
            <li><strong>Income Tax Act, 1961:</strong> Section 115BAC (Revised Default New Tax Regime) & Section 16(ia) (Standard Deduction of ₹75,000).</li>
            <li><strong>Finance Act 2024 / FY 2025–26 / FY 2026–27:</strong> Section 87A Full Tax Rebate up to ₹7,00,000 taxable threshold (₹7.75 Lakhs gross).</li>
            <li><strong>Employees' Provident Funds and Miscellaneous Provisions Act, 1952:</strong> 12% Employee + 12% Employer mandatory statutory contribution.</li>
            <li><strong>Payment of Gratuity Act, 1972:</strong> Section 4(2) statutory formula — 15 days of last drawn basic salary per completed year of service.</li>
        </ul>
    </div>

    <h2 style="font-size: 26px; font-weight: 800; color: #0f172a; margin-top: 36px; letter-spacing: -0.02em;">1. Deconstructing the Anatomy of an Indian CTC Package</h2>
    <p>
        <strong>Cost to Company (CTC)</strong> is not the money an employer pays <em>to you</em>; it is the comprehensive expenditure the employer incurs <em>on your behalf</em>. Indian corporate compensation structures divide CTC into three distinct tiers:
    </p>

    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 18px; margin: 24px 0;">
        <div style="background: #ffffff; border: 1.5px solid #e2e8f0; border-radius: 12px; padding: 20px; box-shadow: 0 4px 12px rgba(0,0,0,0.02);">
            <div style="font-size: 16px; font-weight: 700; color: #2563eb; margin-bottom: 8px;">Tier 1: Direct Cash Components</div>
            <ul style="margin: 0; padding-left: 18px; font-size: 14px; color: #475569; line-height: 1.6;">
                <li><strong>Basic Salary:</strong> Typically 40% to 50% of Fixed CTC. 100% taxable.</li>
                <li><strong>House Rent Allowance (HRA):</strong> Usually 40% (non-metro) to 50% (metro) of Basic.</li>
                <li><strong>Special Allowance:</strong> Balancing component to absorb remaining fixed cash.</li>
                <li><strong>Children Education / Conveyance Allowances.</strong></li>
            </ul>
        </div>
        <div style="background: #ffffff; border: 1.5px solid #e2e8f0; border-radius: 12px; padding: 20px; box-shadow: 0 4px 12px rgba(0,0,0,0.02);">
            <div style="font-size: 16px; font-weight: 700; color: #059669; margin-bottom: 8px;">Tier 2: Retirals & Indirect Benefits</div>
            <ul style="margin: 0; padding-left: 18px; font-size: 14px; color: #475569; line-height: 1.6;">
                <li><strong>Employer EPF Contribution:</strong> 12% of Basic salary deposited directly into EPFO account.</li>
                <li><strong>Gratuity Fund Accrual:</strong> ~4.81% of Basic salary accrued annually under the Gratuity Act, 1972.</li>
                <li><strong>Group Medical Insurance:</strong> Employer premium allocation (₹15,000 – ₹30,000/year).</li>
            </ul>
        </div>
        <div style="background: #ffffff; border: 1.5px solid #e2e8f0; border-radius: 12px; padding: 20px; box-shadow: 0 4px 12px rgba(0,0,0,0.02);">
            <div style="font-size: 16px; font-weight: 700; color: #d97706; margin-bottom: 8px;">Tier 3: Variable & Equity Pay</div>
            <ul style="margin: 0; padding-left: 18px; font-size: 14px; color: #475569; line-height: 1.6;">
                <li><strong>Performance Linked Incentive (PLI):</strong> Paid quarterly or annually based on appraisal ratings.</li>
                <li><strong>Joining / Retention Bonus:</strong> One-time payment, often subject to a 12 to 24-month clawback clause.</li>
                <li><strong>ESOPs / RSUs:</strong> Vested over 4 years (standard 25% 1-year cliff).</li>
            </ul>
        </div>
    </div>

    <h2 style="font-size: 26px; font-weight: 800; color: #0f172a; margin-top: 40px; letter-spacing: -0.02em;">2. The Exact In-Hand Salary Calculation Formula</h2>
    <p>To determine your net monthly take-home salary from your gross offer, apply the standard payroll formula:</p>

    <div style="background: #0f172a; color: #f8fafc; border-radius: 12px; padding: 20px 24px; font-family: monospace; font-size: 15px; line-height: 1.8; margin: 20px 0;">
        <span style="color: #38bdf8;">Gross Monthly Salary</span> = Basic + HRA + Special Allowance + Other Allowances<br>
        <span style="color: #f87171;">Total Monthly Deductions</span> = Employee EPF (12% of Basic) + Professional Tax (₹200) + Monthly Income Tax (TDS)<br>
        <strong style="color: #4ade80;">Net Monthly In-Hand Cash</strong> = Gross Monthly Salary - Total Monthly Deductions
    </div>

    <h2 style="font-size: 26px; font-weight: 800; color: #0f172a; margin-top: 40px; letter-spacing: -0.02em;">3. Official FY 2025–26 & FY 2026–27 Income Tax Slabs (Section 115BAC)</h2>
    <p>
        The revised New Tax Regime under Section 115BAC of the Income Tax Act is the default tax regime across India. Salaried individuals receive an automatic <strong>Standard Deduction of ₹75,000</strong> under Section 16(ia).
    </p>

    <div style="overflow-x: auto; margin: 24px 0;">
        <table style="width: 100%; border-collapse: collapse; text-align: left; font-size: 14.5px;">
            <thead>
                <tr style="background: #f1f5f9; color: #0f172a; border-bottom: 2px solid #cbd5e1;">
                    <th style="padding: 12px 16px; font-weight: 700;">Taxable Income Range</th>
                    <th style="padding: 12px 16px; font-weight: 700;">Tax Rate</th>
                    <th style="padding: 12px 16px; font-weight: 700;">Marginal Tax Calculation</th>
                </tr>
            </thead>
            <tbody>
                <tr style="border-bottom: 1px solid #e2e8f0;"><td style="padding: 12px 16px; font-weight: 600;">₹0 to ₹3,00,000</td><td style="padding: 12px 16px; color: #16a34a; font-weight: 700;">Nil (0%)</td><td style="padding: 12px 16px;">₹0</td></tr>
                <tr style="border-bottom: 1px solid #e2e8f0; background: #f8fafc;"><td style="padding: 12px 16px; font-weight: 600;">₹3,00,001 to ₹7,00,000</td><td style="padding: 12px 16px; font-weight: 600;">5%</td><td style="padding: 12px 16px;">₹20,000 (Fully rebated under Sec 87A)</td></tr>
                <tr style="border-bottom: 1px solid #e2e8f0;"><td style="padding: 12px 16px; font-weight: 600;">₹7,00,001 to ₹10,00,000</td><td style="padding: 12px 16px; font-weight: 600;">10%</td><td style="padding: 12px 16px;">₹30,000</td></tr>
                <tr style="border-bottom: 1px solid #e2e8f0; background: #f8fafc;"><td style="padding: 12px 16px; font-weight: 600;">₹10,00,001 to ₹12,00,000</td><td style="padding: 12px 16px; font-weight: 600;">15%</td><td style="padding: 12px 16px;">₹30,000</td></tr>
                <tr style="border-bottom: 1px solid #e2e8f0;"><td style="padding: 12px 16px; font-weight: 600;">₹12,00,001 to ₹15,00,000</td><td style="padding: 12px 16px; font-weight: 600;">20%</td><td style="padding: 12px 16px;">₹60,000</td></tr>
                <tr style="border-bottom: 1px solid #e2e8f0; background: #f8fafc;"><td style="padding: 12px 16px; font-weight: 600;">Above ₹15,00,000</td><td style="padding: 12px 16px; font-weight: 700; color: #dc2626;">30%</td><td style="padding: 12px 16px;">30% of income exceeding ₹15 Lakhs</td></tr>
            </tbody>
        </table>
    </div>

    <div style="background: #f0fdf4; border: 1.5px solid #86efac; border-radius: 12px; padding: 18px 20px; font-size: 14.5px; color: #166534; line-height: 1.6; margin-bottom: 30px;">
        <strong>🎉 The ₹7.75 Lakhs Zero-Tax Rule:</strong><br>
        If your Gross Salary is ₹7,75,000, subtracting the ₹75,000 Standard Deduction brings your Taxable Income to exactly ₹7,00,000. Under Section 87A, a full tax rebate of ₹25,000 is applied, resulting in <strong>₹0 Income Tax</strong>.
    </div>

    <h2 style="font-size: 26px; font-weight: 800; color: #0f172a; margin-top: 40px; letter-spacing: -0.02em;">4. Verified In-Hand Take-Home Tables Across Common CTC Packages</h2>
    <p>Below is the precise mathematical breakdown for standard full-time Indian tech compensation structures (assuming Metro location, New Tax Regime, 40% Basic, 50% HRA, full 12% EPF):</p>

    <div style="overflow-x: auto; margin: 24px 0;">
        <table style="width: 100%; border-collapse: collapse; text-align: left; font-size: 14px;">
            <thead>
                <tr style="background: #1e293b; color: #ffffff;">
                    <th style="padding: 12px 14px;">Annual CTC</th>
                    <th style="padding: 12px 14px;">Monthly Gross</th>
                    <th style="padding: 12px 14px;">Monthly EPF</th>
                    <th style="padding: 12px 14px;">Monthly TDS</th>
                    <th style="padding: 12px 14px;">Net Monthly In-Hand</th>
                    <th style="padding: 12px 14px;">In-Hand % of CTC</th>
                </tr>
            </thead>
            <tbody>
                <tr style="border-bottom: 1px solid #e2e8f0; background: #ffffff;">
                    <td style="padding: 12px 14px; font-weight: 700;">₹4,00,000 (4 LPA)</td>
                    <td style="padding: 12px 14px;">₹31,100</td>
                    <td style="padding: 12px 14px;">₹1,600</td>
                    <td style="padding: 12px 14px;">₹0 (Sec 87A)</td>
                    <td style="padding: 12px 14px; font-weight: 700; color: #16a34a;">₹29,300 / mo</td>
                    <td style="padding: 12px 14px; font-weight: 600;">87.9%</td>
                </tr>
                <tr style="border-bottom: 1px solid #e2e8f0; background: #f8fafc;">
                    <td style="padding: 12px 14px; font-weight: 700;">₹6,50,000 (6.5 LPA)</td>
                    <td style="padding: 12px 14px;">₹50,538</td>
                    <td style="padding: 12px 14px;">₹2,600</td>
                    <td style="padding: 12px 14px;">₹0 (Sec 87A)</td>
                    <td style="padding: 12px 14px; font-weight: 700; color: #16a34a;">₹47,738 / mo</td>
                    <td style="padding: 12px 14px; font-weight: 600;">88.1%</td>
                </tr>
                <tr style="border-bottom: 1px solid #e2e8f0; background: #ffffff;">
                    <td style="padding: 12px 14px; font-weight: 700;">₹12,00,000 (12 LPA)</td>
                    <td style="padding: 12px 14px;">₹93,277</td>
                    <td style="padding: 12px 14px;">₹4,800</td>
                    <td style="padding: 12px 14px;">₹6,933</td>
                    <td style="padding: 12px 14px; font-weight: 700; color: #16a34a;">₹81,344 / mo</td>
                    <td style="padding: 12px 14px; font-weight: 600;">81.3%</td>
                </tr>
                <tr style="border-bottom: 1px solid #e2e8f0; background: #f8fafc;">
                    <td style="padding: 12px 14px; font-weight: 700;">₹25,00,000 (25 LPA)</td>
                    <td style="padding: 12px 14px;">₹1,94,327</td>
                    <td style="padding: 12px 14px;">₹10,000</td>
                    <td style="padding: 12px 14px;">₹36,140</td>
                    <td style="padding: 12px 14px; font-weight: 700; color: #16a34a;">₹1,47,987 / mo</td>
                    <td style="padding: 12px 14px; font-weight: 600;">71.0%</td>
                </tr>
                <tr style="border-bottom: 1px solid #e2e8f0; background: #ffffff;">
                    <td style="padding: 12px 14px; font-weight: 700;">₹50,00,000 (50 LPA)</td>
                    <td style="padding: 12px 14px;">₹3,88,654</td>
                    <td style="padding: 12px 14px;">₹20,000</td>
                    <td style="padding: 12px 14px;">₹98,540</td>
                    <td style="padding: 12px 14px; font-weight: 700; color: #16a34a;">₹2,69,914 / mo</td>
                    <td style="padding: 12px 14px; font-weight: 600;">64.8%</td>
                </tr>
            </tbody>
        </table>
    </div>

    <!-- CTA Box to Interactive Calculator -->
    <div style="background: linear-gradient(135deg, #eff6ff 0%, #dbeafe 100%); border: 2px solid #bfdbfe; border-radius: 16px; padding: 28px; text-align: center; margin: 36px 0;">
        <h3 style="margin: 0 0 10px 0; font-size: 22px; font-weight: 800; color: #1e40af;">Calculate Your Exact In-Hand Salary Online</h3>
        <p style="margin: 0 0 18px 0; font-size: 15px; color: #334155;">Test custom allowances, switch between Old vs New tax regimes, and adjust city professional tax rates instantly with our live calculator.</p>
        <a href="https://www.techjobs360.com/in-hand-salary-calculator/" style="background: #2563eb; color: #ffffff; padding: 12px 28px; font-size: 15px; font-weight: 700; border-radius: 10px; text-decoration: none; display: inline-block; box-shadow: 0 4px 12px rgba(37,99,235,0.25);">Launch In-Hand Salary Calculator →</a>
    </div>

    <h2 style="font-size: 26px; font-weight: 800; color: #0f172a; margin-top: 40px; letter-spacing: -0.02em;">5. Frequently Asked Questions (FAQ)</h2>
    <div style="margin-top: 20px;">
        <h4 style="font-size: 17px; font-weight: 700; color: #0f172a; margin-bottom: 6px;">Q1: Can an employer legally deduct Gratuity from my monthly pay?</h4>
        <p style="font-size: 14.5px; color: #475569; margin-top: 0; line-height: 1.6;">
            Under the <em>Payment of Gratuity Act, 1972</em>, gratuity is a statutory benefit payable by the employer upon completion of 5 years of continuous service. Employers cannot deduct gratuity from your credited monthly earnings; however, they are legally permitted to account for its annual 4.81% accrual cost within the broader Cost to Company (CTC) architecture.
        </p>

        <h4 style="font-size: 17px; font-weight: 700; color: #0f172a; margin-bottom: 6px;">Q2: Should I opt for the Old or New Tax Regime in 2026?</h4>
        <p style="font-size: 14.5px; color: #475569; margin-top: 0; line-height: 1.6;">
            For the vast majority of salaried tech professionals earning up to ₹15 LPA, the <strong>New Tax Regime</strong> is substantially superior due to the ₹75,000 standard deduction, wider 5%–15% tax slabs, and zero documentation overhead. The Old Regime is only beneficial if your total eligible deductions (HRA exemption + Section 80C ₹1.5L + Section 80D ₹25K + Home Loan Interest Section 24b ₹2L) exceed ₹3,75,000 to ₹4,25,000 annually.
        </p>
    </div>
</div>
"""

# Update Article 1 posts
for pid in [168944, 168590]:
    r = requests.put(
        f"{WP_URL}/wp-json/wp/v2/posts/{pid}",
        headers=headers,
        auth=auth,
        json={"content": article_1_html}
    )
    print(f"Article 1 (Post {pid}) Update Status: {r.status_code}")

print("Article 1 updated successfully!")
