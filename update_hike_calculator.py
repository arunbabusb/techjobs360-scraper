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

print("Updating Tech CTC Hike & Negotiation Suite (Page 19881)...")

hike_calc_html = """
<div class="tj360-calculator-wrapper google-anno-skip" data-google-anno-skip="true" style="font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; max-width: 1150px; margin: 0 auto; color: #0f172a;">

    <!-- Top Hero Header -->
    <div style="background: linear-gradient(135deg, #ffffff 0%, #f8fafc 100%); border: 2px solid #e2e8f0; border-radius: 20px; padding: 36px 32px; margin-bottom: 28px; text-align: center; box-shadow: 0 10px 25px rgba(0,0,0,0.03);">
        <span style="background: #eff6ff; color: #2563eb; font-size: 12.5px; font-weight: 700; text-transform: uppercase; letter-spacing: 1.2px; padding: 6px 16px; border-radius: 20px; display: inline-block; margin-bottom: 12px; border: 1px solid #bfdbfe;">Tech Career & Negotiation Suite 2026</span>
        <h1 style="margin: 0 0 10px 0; font-size: 32px; font-weight: 800; color: #0f172a; line-height: 1.25; letter-spacing: -0.02em;">Tech Salary & CTC Hike Negotiation Calculator</h1>
        <p style="margin: 0 auto; max-width: 760px; font-size: 16px; color: #475569; line-height: 1.6;">Calculate your next job offer CTC hike, compare real in-hand monthly take-home increases (post-tax), and Benchmark your target compensation against 2026 Indian Tech Hub percentiles (Bengaluru, Hyderabad, Pune, Remote).</p>
    </div>

    <!-- Main 2-Column Grid -->
    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(350px, 1fr)); gap: 28px; margin-bottom: 36px;">
        
        <!-- Left: Input Controls -->
        <div style="background: #ffffff; border: 2px solid #e2e8f0; border-radius: 18px; padding: 28px; box-shadow: 0 4px 20px rgba(0,0,0,0.03);">
            <h3 style="margin: 0 0 20px 0; font-size: 18px; font-weight: 700; color: #0f172a; border-bottom: 2px solid #f1f5f9; padding-bottom: 12px;">
                📈 Current CTC & Target Offer
            </h3>

            <div style="margin-bottom: 20px;">
                <label style="display: flex; justify-content: space-between; font-size: 14px; font-weight: 600; color: #1e293b; margin-bottom: 8px;">
                    <span>Current Annual CTC</span>
                    <span id="curr-ctc-badge" style="color: #2563eb; font-weight: 700; background: #eff6ff; padding: 2px 8px; border-radius: 6px;">₹10,00,000 / yr</span>
                </label>
                <div style="position: relative; margin-bottom: 8px;">
                    <span style="position: absolute; left: 14px; top: 12px; font-size: 16px; font-weight: 700; color: #64748b;">₹</span>
                    <input type="number" id="tj-curr-ctc" value="1000000" min="100000" step="50000" style="width: 100%; padding: 12px 14px 12px 36px; border: 2px solid #cbd5e1; border-radius: 10px; font-size: 16px; font-weight: 700; color: #0f172a; outline: none;" oninput="tjCalcHike()" />
                </div>
            </div>

            <div style="margin-bottom: 20px;">
                <label style="display: flex; justify-content: space-between; font-size: 14px; font-weight: 600; color: #1e293b; margin-bottom: 8px;">
                    <span>Expected Hike Percentage (%)</span>
                    <span id="hike-val-badge" style="color: #2563eb; font-weight: 700; background: #eff6ff; padding: 2px 8px; border-radius: 6px;">35%</span>
                </label>
                <input type="range" id="tj-hike-slider" min="10" max="150" step="5" value="35" style="width: 100%; accent-color: #2563eb; cursor: pointer;" oninput="document.getElementById('hike-val-badge').innerText = this.value + '%'; tjCalcHike();" />
                <div style="display: flex; gap: 6px; margin-top: 8px;">
                    <button type="button" onclick="tjSetQuickHike(20)" style="flex: 1; padding: 6px; border: 1px solid #cbd5e1; border-radius: 6px; background: #f8fafc; font-size: 12px; font-weight: 600; cursor: pointer; color: #334155;">20% (Standard)</button>
                    <button type="button" onclick="tjSetQuickHike(35)" style="flex: 1; padding: 6px; border: 1px solid #cbd5e1; border-radius: 6px; background: #f8fafc; font-size: 12px; font-weight: 600; cursor: pointer; color: #334155;">35% (Good)</button>
                    <button type="button" onclick="tjSetQuickHike(50)" style="flex: 1; padding: 6px; border: 1px solid #cbd5e1; border-radius: 6px; background: #f8fafc; font-size: 12px; font-weight: 600; cursor: pointer; color: #334155;">50% (Product)</button>
                    <button type="button" onclick="tjSetQuickHike(100)" style="flex: 1; padding: 6px; border: 1px solid #cbd5e1; border-radius: 6px; background: #f8fafc; font-size: 12px; font-weight: 600; cursor: pointer; color: #334155;">100% (Unicorn)</button>
                </div>
            </div>

            <!-- Experience Tier Benchmarks -->
            <div>
                <label style="display: block; font-size: 14px; font-weight: 600; color: #1e293b; margin-bottom: 8px;">
                    Experience Level Market Benchmark
                </label>
                <select id="tj-exp-tier" style="width: 100%; padding: 10px 12px; border: 2px solid #cbd5e1; border-radius: 10px; font-size: 14px; font-weight: 600; color: #0f172a; background: #fff;" onchange="tjApplyTierBenchmark();">
                    <option value="0-2">0 – 2 Years (Entry / SDE 1) : Market Avg ₹6L – ₹14L</option>
                    <option value="3-5" selected>3 – 5 Years (Mid / SDE 2) : Market Avg ₹14L – ₹28L</option>
                    <option value="6-9">6 – 9 Years (Senior / Lead) : Market Avg ₹28L – ₹55L</option>
                    <option value="10+">10+ Years (Staff / Principal / EM) : Market Avg ₹55L – ₹1.2Cr+</option>
                </select>
            </div>
        </div>

        <!-- Right: Results & Impact -->
        <div style="display: flex; flex-direction: column; gap: 20px;">
            <div style="background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%); color: #ffffff; border-radius: 18px; padding: 32px 28px; box-shadow: 0 10px 30px rgba(15,23,42,0.15); text-align: center;">
                <div style="font-size: 13px; font-weight: 700; text-transform: uppercase; letter-spacing: 1.5px; color: #93c5fd; margin-bottom: 8px;">Target Offer CTC</div>
                <div id="tj-new-ctc-badge" style="font-size: 40px; font-weight: 900; color: #38bdf8; letter-spacing: -0.03em; margin-bottom: 6px;">₹13,50,000 / yr</div>
                <div id="tj-hike-diff-badge" style="font-size: 15px; color: #86efac; font-weight: 700;">Absolute Increase: +₹3,50,000 / yr</div>
                
                <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-top: 22px; padding-top: 18px; border-top: 1px solid rgba(255,255,255,0.12);">
                    <div>
                        <div style="font-size: 12px; color: #94a3b8;">Current In-Hand (Est.)</div>
                        <div id="tj-curr-inhand" style="font-size: 17px; font-weight: 700; color: #cbd5e1; margin-top: 2px;">₹68,500 / mo</div>
                    </div>
                    <div>
                        <div style="font-size: 12px; color: #94a3b8;">New In-Hand (Est.)</div>
                        <div id="tj-new-inhand" style="font-size: 17px; font-weight: 700; color: #38bdf8; margin-top: 2px;">₹89,200 / mo</div>
                    </div>
                </div>
            </div>

            <!-- In-Hand Difference Card -->
            <div style="background: #ffffff; border: 2px solid #e2e8f0; border-radius: 18px; padding: 24px; box-shadow: 0 4px 15px rgba(0,0,0,0.02);">
                <h4 style="margin: 0 0 14px 0; font-size: 16px; font-weight: 700; color: #0f172a;">
                    💰 Monthly Cashflow Growth
                </h4>
                <div style="display: flex; justify-content: space-between; align-items: center; background: #f0fdf4; border: 1.5px solid #bbf7d0; border-radius: 12px; padding: 14px 16px;">
                    <div>
                        <div style="font-size: 13px; color: #166534; font-weight: 600;">Net Monthly In-Pocket Increase</div>
                        <div style="font-size: 11.5px; color: #4ade80;">Post-EPF and Post-TDS Net Impact</div>
                    </div>
                    <div id="tj-monthly-hike" style="font-size: 22px; font-weight: 800; color: #15803d;">+₹20,700 / mo</div>
                </div>
            </div>
        </div>
    </div>

    <!-- Negotiation Scripts & Strategy Guide -->
    <div style="background: #ffffff; border: 2px solid #e2e8f0; border-radius: 18px; padding: 32px; margin-bottom: 32px; box-shadow: 0 4px 20px rgba(0,0,0,0.02);">
        <h3 style="margin: 0 0 16px 0; font-size: 22px; font-weight: 800; color: #0f172a;">
            🎯 Strategic Negotiation Framework for Indian Tech Professionals
        </h3>
        <p style="color: #475569; font-size: 15px; line-height: 1.6; margin-bottom: 20px;">
            When negotiating with HR or Talent Acquisition in India, never negotiate purely on percentage hike. Always anchor negotiations on <strong>Market Value, Cross-Offer Leverage, and Fixed Base Cash</strong>.
        </p>

        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 18px;">
            <div style="background: #f8fafc; border: 1.5px solid #e2e8f0; border-radius: 12px; padding: 18px;">
                <div style="font-weight: 700; color: #1e293b; font-size: 15px; margin-bottom: 6px;">1. The Competing Offer Anchor</div>
                <p style="font-size: 13.5px; color: #475569; line-height: 1.5; margin: 0;">
                    <em>"I have another advanced-stage discussion offering ₹[Target] fixed. Because I'm genuinely excited about [Company]'s engineering challenges and culture, matching this fixed base would allow me to sign immediately."</em>
                </p>
            </div>
            <div style="background: #f8fafc; border: 1.5px solid #e2e8f0; border-radius: 12px; padding: 18px;">
                <div style="font-weight: 700; color: #1e293b; font-size: 15px; margin-bottom: 6px;">2. The Joining Bonus Leverage</div>
                <p style="font-size: 13.5px; color: #475569; line-height: 1.5; margin: 0;">
                    <em>"If the fixed base is capped by your internal pay bands, can we bridge the gap with a ₹2,00,000 – ₹4,00,000 joining/sign-on bonus to offset my upcoming annual appraisal bonus?"</em>
                </p>
            </div>
        </div>
    </div>
</div>

<script>
function tjSetQuickHike(pct) {
    document.getElementById('tj-hike-slider').value = pct;
    document.getElementById('hike-val-badge').innerText = pct + '%';
    tjCalcHike();
}

function tjEstimateInHand(annualCTC) {
    const basic = annualCTC * 0.40;
    const epfAnnual = basic * 0.12;
    const ptAnnual = 2400;
    
    // Quick New Regime Tax Estimate
    let taxable = Math.max(0, annualCTC - 75000);
    let tax = 0;
    if (taxable <= 700000) {
        tax = 0;
    } else {
        if (taxable > 1500000) tax = 140000 + (taxable - 1500000) * 0.30;
        else if (taxable > 1200000) tax = 80000 + (taxable - 1200000) * 0.20;
        else if (taxable > 1000000) tax = 50000 + (taxable - 1000000) * 0.15;
        else if (taxable > 700000) tax = 20000 + (taxable - 700000) * 0.10;
        else if (taxable > 300000) tax = (taxable - 300000) * 0.05;
    }
    tax = tax * 1.04;
    
    const inHandAnnual = Math.max(0, annualCTC - (epfAnnual + ptAnnual + tax));
    return inHandAnnual / 12;
}

function tjCalcHike() {
    const curr = parseFloat(document.getElementById('tj-curr-ctc').value) || 0;
    const hikePct = parseFloat(document.getElementById('tj-hike-slider').value) || 0;

    document.getElementById('curr-ctc-badge').innerText = '₹' + Math.round(curr).toLocaleString('en-IN') + ' / yr';

    const newCTC = curr + (curr * (hikePct / 100));
    const diff = newCTC - curr;

    const currInHand = tjEstimateInHand(curr);
    const newInHand = tjEstimateInHand(newCTC);
    const inHandDiff = newInHand - currInHand;

    document.getElementById('tj-new-ctc-badge').innerText = '₹' + Math.round(newCTC).toLocaleString('en-IN') + ' / yr';
    document.getElementById('tj-hike-diff-badge').innerText = 'Absolute Increase: +₹' + Math.round(diff).toLocaleString('en-IN') + ' / yr';
    document.getElementById('tj-curr-inhand').innerText = '₹' + Math.round(currInHand).toLocaleString('en-IN') + ' / mo';
    document.getElementById('tj-new-inhand').innerText = '₹' + Math.round(newInHand).toLocaleString('en-IN') + ' / mo';
    document.getElementById('tj-monthly-hike').innerText = '+₹' + Math.round(inHandDiff).toLocaleString('en-IN') + ' / mo';
}

document.addEventListener('DOMContentLoaded', tjCalcHike);
setTimeout(tjCalcHike, 300);
</script>
"""

res = requests.put(
    f"{WP_URL}/wp-json/wp/v2/pages/19881",
    headers=headers,
    auth=auth,
    json={"content": hike_calc_html}
)
print(f"Page 19881 (Tech Salary & CTC Hike Calculator) Update Status: {res.status_code}")
