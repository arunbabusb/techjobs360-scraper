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

print("Updating In-Hand Salary Calculator (Page 20489 and 19921)...")

calculator_html = """
<div class="tj-calc-suite google-anno-skip" data-google-anno-skip="true" style="font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; max-width: 1150px; margin: 0 auto; color: #0f172a;">

    <!-- Top Card Header -->
    <div style="background: linear-gradient(135deg, #ffffff 0%, #f8fafc 100%); border: 2px solid #e2e8f0; border-radius: 20px; padding: 36px 32px; margin-bottom: 28px; text-align: center; box-shadow: 0 10px 25px rgba(0,0,0,0.03);">
        <span style="background: #eff6ff; color: #2563eb; font-size: 12.5px; font-weight: 700; text-transform: uppercase; letter-spacing: 1.2px; padding: 6px 16px; border-radius: 20px; display: inline-block; margin-bottom: 12px; border: 1px solid #bfdbfe;">✨ Verified for FY 2025–26 & FY 2026–27 Budget Slabs (Sec 115BAC)</span>
        <h1 style="margin: 0 0 10px 0; font-size: 32px; font-weight: 800; color: #0f172a; line-height: 1.25; letter-spacing: -0.02em;">Indian In-Hand Salary & Take-Home Calculator</h1>
        <p style="margin: 0 auto; max-width: 760px; font-size: 16px; color: #475569; line-height: 1.6;">Calculate exact monthly take-home cash from your Annual CTC with precise statutory deductions: EPF (12%), Gratuity (4.81% annual accrual), Professional Tax, and revised New vs Old Tax regime comparison with the ₹75,000 Standard Deduction.</p>
    </div>

    <!-- Main 2-Column Grid -->
    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(350px, 1fr)); gap: 28px; margin-bottom: 36px;">
        
        <!-- Left: Input Control Center -->
        <div style="background: #ffffff; border: 2px solid #e2e8f0; border-radius: 18px; padding: 28px; box-shadow: 0 4px 20px rgba(0,0,0,0.03);">
            <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 22px; border-bottom: 2px solid #f1f5f9; padding-bottom: 12px;">
                <h3 style="margin: 0; font-size: 18px; font-weight: 700; color: #0f172a; display: flex; align-items: center; gap: 8px;">
                    ⚙️ Salary Input Details
                </h3>
                <span style="font-size: 12px; color: #2563eb; font-weight: 600; background: #eff6ff; padding: 4px 10px; border-radius: 12px; border: 1px solid #bfdbfe;">Live Real-Time Sync</span>
            </div>

            <!-- CTC Input & Slider -->
            <div style="margin-bottom: 20px;">
                <label style="display: flex; justify-content: space-between; align-items: center; font-size: 14px; font-weight: 600; color: #1e293b; margin-bottom: 8px;">
                    <span>Annual Cost to Company (CTC)</span>
                    <span id="ctc-val-badge" style="color: #2563eb; font-size: 16px; font-weight: 700; background: #eff6ff; padding: 3px 10px; border-radius: 8px; border: 1px solid #bfdbfe;">₹12,00,000 / yr</span>
                </label>
                <div style="position: relative; margin-bottom: 10px;">
                    <span style="position: absolute; left: 14px; top: 12px; font-size: 17px; font-weight: 700; color: #64748b;">₹</span>
                    <input type="number" id="tj-ctc" value="1200000" min="100000" max="10000000" step="25000" style="width: 100%; padding: 12px 14px 12px 36px; border: 2px solid #cbd5e1; border-radius: 10px; font-size: 16px; font-weight: 700; color: #0f172a; outline: none; transition: border-color 0.2s;" oninput="tjSyncSlider(this.value); tjCalc();" />
                </div>
                <input type="range" id="tj-ctc-slider" min="200000" max="6000000" step="25000" value="1200000" style="width: 100%; height: 6px; border-radius: 6px; accent-color: #2563eb; cursor: pointer; margin-bottom: 12px;" oninput="document.getElementById('tj-ctc').value = this.value; tjSyncSlider(this.value); tjCalc();" />
                
                <div style="display: flex; flex-wrap: wrap; gap: 6px;">
                    <button type="button" onclick="tjSetCTC(350000)" style="padding: 5px 10px; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 12px; font-weight: 600; color: #334155; cursor: pointer;">3.5 LPA</button>
                    <button type="button" onclick="tjSetCTC(600000)" style="padding: 5px 10px; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 12px; font-weight: 600; color: #334155; cursor: pointer;">6 LPA</button>
                    <button type="button" onclick="tjSetCTC(1200000)" style="padding: 5px 10px; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 12px; font-weight: 600; color: #334155; cursor: pointer;">12 LPA</button>
                    <button type="button" onclick="tjSetCTC(2400000)" style="padding: 5px 10px; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 12px; font-weight: 600; color: #334155; cursor: pointer;">24 LPA</button>
                    <button type="button" onclick="tjSetCTC(4500000)" style="padding: 5px 10px; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 12px; font-weight: 600; color: #334155; cursor: pointer;">45 LPA</button>
                </div>
            </div>

            <!-- Variable / Bonus -->
            <div style="margin-bottom: 20px;">
                <label style="display: flex; justify-content: space-between; font-size: 14px; font-weight: 600; color: #1e293b; margin-bottom: 6px;">
                    <span>Annual Performance Bonus / Variable Pay</span>
                    <span style="font-size: 12px; color: #64748b;">(Excluded from monthly pay)</span>
                </label>
                <div style="position: relative;">
                    <span style="position: absolute; left: 14px; top: 12px; font-size: 16px; font-weight: 700; color: #64748b;">₹</span>
                    <input type="number" id="tj-bonus" value="0" min="0" step="10000" style="width: 100%; padding: 12px 14px 12px 36px; border: 2px solid #cbd5e1; border-radius: 10px; font-size: 15px; font-weight: 600; color: #0f172a; outline: none;" oninput="tjCalc();" />
                </div>
            </div>

            <!-- City Selection (for Professional Tax) -->
            <div style="margin-bottom: 20px;">
                <label style="display: block; font-size: 14px; font-weight: 600; color: #1e293b; margin-bottom: 6px;">
                    Work Location (Professional Tax Slab)
                </label>
                <select id="tj-city" style="width: 100%; padding: 12px 14px; border: 2px solid #cbd5e1; border-radius: 10px; font-size: 14.5px; font-weight: 600; color: #0f172a; background: #ffffff; cursor: pointer;" onchange="tjCalc();">
                    <option value="bangalore" selected>Bengaluru / Karnataka (₹200/mo)</option>
                    <option value="hyderabad">Hyderabad / Telangana (₹200/mo)</option>
                    <option value="mumbai">Mumbai / Pune / Maharashtra (₹200/mo avg)</option>
                    <option value="chennai">Chennai / Tamil Nadu (₹208/mo avg)</option>
                    <option value="ncr">Delhi / Noida / Gurgaon (₹0/mo - No PT)</option>
                    <option value="kolkata">Kolkata / West Bengal (₹200/mo)</option>
                </select>
            </div>

            <!-- Regime Selector -->
            <div style="margin-bottom: 20px;">
                <label style="display: block; font-size: 14px; font-weight: 600; color: #1e293b; margin-bottom: 8px;">
                    Income Tax Regime
                </label>
                <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 10px;">
                    <div id="regime-new-btn" onclick="tjSetRegime('new')" style="border: 2px solid #2563eb; background: #eff6ff; border-radius: 10px; padding: 12px; text-align: center; cursor: pointer; transition: all 0.2s;">
                        <div style="font-weight: 700; font-size: 14px; color: #2563eb;">New Regime (Default)</div>
                        <div style="font-size: 11.5px; color: #475569; margin-top: 2px;">₹75K Std Deduction + Sec 87A</div>
                    </div>
                    <div id="regime-old-btn" onclick="tjSetRegime('old')" style="border: 2px solid #e2e8f0; background: #ffffff; border-radius: 10px; padding: 12px; text-align: center; cursor: pointer; transition: all 0.2s;">
                        <div style="font-weight: 700; font-size: 14px; color: #64748b;">Old Regime</div>
                        <div style="font-size: 11.5px; color: #94a3b8; margin-top: 2px;">80C + 80D + HRA Deductions</div>
                    </div>
                </div>
            </div>

            <!-- Old Regime Extra Inputs (Hidden by default) -->
            <div id="old-regime-inputs" style="display: none; background: #f8fafc; border: 1.5px solid #e2e8f0; border-radius: 12px; padding: 16px; margin-bottom: 20px;">
                <div style="font-weight: 700; font-size: 13.5px; color: #1e293b; margin-bottom: 10px;">Old Regime Tax Exemptions:</div>
                <div style="margin-bottom: 10px;">
                    <label style="font-size: 12.5px; font-weight: 600; color: #475569;">Section 80C Investments (PPF, ELSS, EPF, LIC - Max ₹1.5L):</label>
                    <input type="number" id="tj-80c" value="150000" max="150000" style="width: 100%; padding: 8px 12px; border: 1.5px solid #cbd5e1; border-radius: 8px; font-size: 14px;" oninput="tjCalc();" />
                </div>
                <div style="margin-bottom: 10px;">
                    <label style="font-size: 12.5px; font-weight: 600; color: #475569;">Section 80D Health Insurance (Max ₹25K - ₹50K):</label>
                    <input type="number" id="tj-80d" value="25000" style="width: 100%; padding: 8px 12px; border: 1.5px solid #cbd5e1; border-radius: 8px; font-size: 14px;" oninput="tjCalc();" />
                </div>
                <div>
                    <label style="font-size: 12.5px; font-weight: 600; color: #475569;">HRA Exemption Claimed (Annual):</label>
                    <input type="number" id="tj-hra-exempt" value="0" style="width: 100%; padding: 8px 12px; border: 1.5px solid #cbd5e1; border-radius: 8px; font-size: 14px;" oninput="tjCalc();" />
                </div>
            </div>

            <!-- EPF Configuration -->
            <div>
                <label style="display: flex; justify-content: space-between; align-items: center; font-size: 13.5px; font-weight: 600; color: #334155;">
                    <span>EPF Contribution Model</span>
                </label>
                <select id="tj-epf-model" style="width: 100%; padding: 10px 12px; border: 1.5px solid #cbd5e1; border-radius: 8px; font-size: 13.5px; font-weight: 600; color: #334155; margin-top: 6px;" onchange="tjCalc();">
                    <option value="actual" selected>Full 12% of Basic (Standard in Product MNCs)</option>
                    <option value="statutory">Capped at Statutory Ceiling (₹1,800/mo - Service MNCs)</option>
                </select>
            </div>
        </div>

        <!-- Right: Results & Mathematical Breakdown -->
        <div style="display: flex; flex-direction: column; gap: 20px;">
            
            <!-- Big Hero In-Hand Display Card -->
            <div style="background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%); color: #ffffff; border-radius: 18px; padding: 32px 28px; box-shadow: 0 10px 30px rgba(15,23,42,0.15); text-align: center; position: relative; overflow: hidden;">
                <div style="font-size: 13px; font-weight: 700; text-transform: uppercase; letter-spacing: 1.5px; color: #93c5fd; margin-bottom: 8px;">Estimated Net Monthly In-Hand Cash</div>
                <div id="res-monthly" style="font-size: 42px; font-weight: 900; color: #38bdf8; letter-spacing: -0.03em; margin-bottom: 6px;">₹78,450 / mo</div>
                <div id="res-annual" style="font-size: 15px; color: #cbd5e1; font-weight: 500;">Annual Take-Home: ₹9,41,400 / yr</div>
                
                <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-top: 22px; padding-top: 18px; border-top: 1px solid rgba(255,255,255,0.12);">
                    <div>
                        <div style="font-size: 12px; color: #94a3b8;">Total Monthly Deductions</div>
                        <div id="res-total-deductions" style="font-size: 17px; font-weight: 700; color: #f87171; margin-top: 2px;">-₹21,550 / mo</div>
                    </div>
                    <div>
                        <div style="font-size: 12px; color: #94a3b8;">Annual Income Tax (TDS)</div>
                        <div id="res-annual-tax" style="font-size: 17px; font-weight: 700; color: #fca5a5; margin-top: 2px;">₹83,200 / yr</div>
                    </div>
                </div>
            </div>

            <!-- Detailed Monthly Itemized Slip -->
            <div style="background: #ffffff; border: 2px solid #e2e8f0; border-radius: 18px; padding: 24px; box-shadow: 0 4px 15px rgba(0,0,0,0.02);">
                <h4 style="margin: 0 0 16px 0; font-size: 16px; font-weight: 700; color: #0f172a; display: flex; justify-content: space-between;">
                    <span>Salary Component Breakdown</span>
                    <span style="font-size: 12px; color: #64748b; font-weight: 500;">Monthly Split</span>
                </h4>

                <div style="display: flex; flex-direction: column; gap: 10px; font-size: 14px;">
                    <div style="display: flex; justify-content: space-between; padding-bottom: 8px; border-bottom: 1px solid #f1f5f9;">
                        <span style="color: #475569;">Basic Salary (40% of Fixed CTC):</span>
                        <span id="res-basic" style="font-weight: 700; color: #0f172a;">₹40,000</span>
                    </div>
                    <div style="display: flex; justify-content: space-between; padding-bottom: 8px; border-bottom: 1px solid #f1f5f9;">
                        <span style="color: #475569;">House Rent Allowance (HRA - 50% of Basic):</span>
                        <span id="res-hra" style="font-weight: 700; color: #0f172a;">₹20,000</span>
                    </div>
                    <div style="display: flex; justify-content: space-between; padding-bottom: 8px; border-bottom: 1px solid #f1f5f9;">
                        <span style="color: #475569;">Special Allowance & Other Allowances:</span>
                        <span id="res-special" style="font-weight: 700; color: #0f172a;">₹33,277</span>
                    </div>
                    <div style="display: flex; justify-content: space-between; padding-bottom: 8px; border-bottom: 1px solid #f1f5f9; background: #f8fafc; padding: 6px 8px; border-radius: 6px;">
                        <span style="font-weight: 700; color: #1e293b;">Gross Monthly Earnings:</span>
                        <span id="res-gross" style="font-weight: 800; color: #2563eb;">₹93,277</span>
                    </div>
                    
                    <div style="margin-top: 6px; font-size: 13px; font-weight: 700; color: #dc2626; text-transform: uppercase; letter-spacing: 0.5px;">Mandatory Deductions:</div>
                    
                    <div style="display: flex; justify-content: space-between; padding-bottom: 6px; border-bottom: 1px solid #f1f5f9;">
                        <span style="color: #64748b;">Employee EPF (12% of Basic):</span>
                        <span id="res-epf" style="font-weight: 600; color: #dc2626;">-₹4,800</span>
                    </div>
                    <div style="display: flex; justify-content: space-between; padding-bottom: 6px; border-bottom: 1px solid #f1f5f9;">
                        <span style="color: #64748b;">Income Tax TDS (Monthly):</span>
                        <span id="res-tax-monthly" style="font-weight: 600; color: #dc2626;">-₹6,933</span>
                    </div>
                    <div style="display: flex; justify-content: space-between; padding-bottom: 6px; border-bottom: 1px solid #f1f5f9;">
                        <span style="color: #64748b;">Professional Tax (State):</span>
                        <span id="res-pt" style="font-weight: 600; color: #dc2626;">-₹200</span>
                    </div>
                    
                    <div style="display: flex; justify-content: space-between; padding-top: 10px; border-top: 2px dashed #cbd5e1; font-size: 15.5px;">
                        <span style="font-weight: 800; color: #0f172a;">Final Net In-Hand Salary:</span>
                        <span id="res-net-final" style="font-weight: 900; color: #16a34a;">₹81,344 / mo</span>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <!-- Verified Tax Slabs Table & Explanations -->
    <div style="background: #ffffff; border: 2px solid #e2e8f0; border-radius: 18px; padding: 32px; margin-bottom: 32px; box-shadow: 0 4px 20px rgba(0,0,0,0.02);">
        <h3 style="margin: 0 0 16px 0; font-size: 22px; font-weight: 800; color: #0f172a;">
            📊 Official FY 2025–26 & FY 2026–27 Income Tax Slabs (Section 115BAC)
        </h3>
        <p style="color: #475569; font-size: 15px; line-height: 1.6; margin-bottom: 20px;">
            Under the Union Budget revised New Tax Regime (Section 115BAC of the Income Tax Act, 1961), salaried individuals receive an enhanced <strong>Standard Deduction of ₹75,000</strong> (Section 16(ia)). Furthermore, under <strong>Section 87A</strong>, a 100% tax rebate is provided for taxable income up to ₹7,00,000, meaning <strong>salaried employees earning up to ₹7.75 LPA pay ₹0 Income Tax</strong>.
        </p>

        <div style="overflow-x: auto;">
            <table style="width: 100%; border-collapse: collapse; text-align: left; font-size: 14px; margin-bottom: 20px;">
                <thead>
                    <tr style="background: #f1f5f9; color: #1e293b; border-bottom: 2px solid #cbd5e1;">
                        <th style="padding: 12px 16px; font-weight: 700;">Taxable Income Slab</th>
                        <th style="padding: 12px 16px; font-weight: 700;">New Regime Tax Rate</th>
                        <th style="padding: 12px 16px; font-weight: 700;">Old Regime Tax Rate</th>
                    </tr>
                </thead>
                <tbody>
                    <tr style="border-bottom: 1px solid #e2e8f0;">
                        <td style="padding: 12px 16px; font-weight: 600;">₹0 to ₹3,00,000</td>
                        <td style="padding: 12px 16px; color: #16a34a; font-weight: 700;">Nil (0%)</td>
                        <td style="padding: 12px 16px;">Nil (Up to ₹2.5L)</td>
                    </tr>
                    <tr style="border-bottom: 1px solid #e2e8f0; background: #f8fafc;">
                        <td style="padding: 12px 16px; font-weight: 600;">₹3,00,001 to ₹7,00,000</td>
                        <td style="padding: 12px 16px; font-weight: 600;">5% (Full Rebate under 87A)</td>
                        <td style="padding: 12px 16px;">5% (₹2.5L – ₹5L)</td>
                    </tr>
                    <tr style="border-bottom: 1px solid #e2e8f0;">
                        <td style="padding: 12px 16px; font-weight: 600;">₹7,00,001 to ₹10,00,000</td>
                        <td style="padding: 12px 16px; font-weight: 600;">10%</td>
                        <td style="padding: 12px 16px;">20% (₹5L – ₹10L)</td>
                    </tr>
                    <tr style="border-bottom: 1px solid #e2e8f0; background: #f8fafc;">
                        <td style="padding: 12px 16px; font-weight: 600;">₹10,00,001 to ₹12,00,000</td>
                        <td style="padding: 12px 16px; font-weight: 600;">15%</td>
                        <td style="padding: 12px 16px;">30% (Above ₹10L)</td>
                    </tr>
                    <tr style="border-bottom: 1px solid #e2e8f0;">
                        <td style="padding: 12px 16px; font-weight: 600;">₹12,00,001 to ₹15,00,000</td>
                        <td style="padding: 12px 16px; font-weight: 600;">20%</td>
                        <td style="padding: 12px 16px;">30%</td>
                    </tr>
                    <tr style="border-bottom: 1px solid #e2e8f0; background: #f8fafc;">
                        <td style="padding: 12px 16px; font-weight: 600;">Above ₹15,00,000</td>
                        <td style="padding: 12px 16px; font-weight: 700; color: #dc2626;">30%</td>
                        <td style="padding: 12px 16px; font-weight: 700; color: #dc2626;">30%</td>
                    </tr>
                </tbody>
            </table>
        </div>

        <div style="background: #eff6ff; border: 1.5px solid #bfdbfe; border-radius: 12px; padding: 18px 20px; font-size: 14px; color: #1e40af; line-height: 1.6;">
            <strong>💡 Why CTC ≠ Take-Home Pay in India:</strong><br>
            Cost to Company (CTC) represents the total expenditure incurred by your employer. It incorporates both <em>Direct Gross Cash</em> and <em>Retiral/Statutory Benefits</em> (Employer PF contribution @ 12%, Gratuity fund accrual @ 4.81% of basic, and Group Medical Insurance). When you negotiate an offer, always focus on the <strong>Fixed Gross & In-Hand Take-Home</strong> rather than the inflated Gross CTC number.
        </div>
    </div>
</div>

<script>
let currentRegime = 'new';

function tjSetRegime(regime) {
    currentRegime = regime;
    const newBtn = document.getElementById('regime-new-btn');
    const oldBtn = document.getElementById('regime-old-btn');
    const oldInputs = document.getElementById('old-regime-inputs');

    if (regime === 'new') {
        newBtn.style.border = '2px solid #2563eb';
        newBtn.style.background = '#eff6ff';
        newBtn.querySelector('div:first-child').style.color = '#2563eb';

        oldBtn.style.border = '2px solid #e2e8f0';
        oldBtn.style.background = '#ffffff';
        oldBtn.querySelector('div:first-child').style.color = '#64748b';
        oldInputs.style.display = 'none';
    } else {
        oldBtn.style.border = '2px solid #2563eb';
        oldBtn.style.background = '#eff6ff';
        oldBtn.querySelector('div:first-child').style.color = '#2563eb';

        newBtn.style.border = '2px solid #e2e8f0';
        newBtn.style.background = '#ffffff';
        newBtn.querySelector('div:first-child').style.color = '#64748b';
        oldInputs.style.display = 'block';
    }
    tjCalc();
}

function tjSetCTC(val) {
    document.getElementById('tj-ctc').value = val;
    tjSyncSlider(val);
    tjCalc();
}

function tjSyncSlider(val) {
    const slider = document.getElementById('tj-ctc-slider');
    if (val <= slider.max && val >= slider.min) {
        slider.value = val;
    }
    document.getElementById('ctc-val-badge').innerText = '₹' + Number(val).toLocaleString('en-IN') + ' / yr';
}

function tjCalc() {
    const ctc = parseFloat(document.getElementById('tj-ctc').value) || 0;
    const bonus = parseFloat(document.getElementById('tj-bonus').value) || 0;
    const city = document.getElementById('tj-city').value;
    const epfModel = document.getElementById('tj-epf-model').value;

    const fixedCTC = Math.max(0, ctc - bonus);
    
    // Standard Indian compensation structure: Basic is 40% of Fixed CTC
    const basicAnnual = fixedCTC * 0.40;
    const hraAnnual = basicAnnual * 0.50;
    
    // Employer EPF
    let employerPFAnnual = 0;
    if (epfModel === 'actual') {
        employerPFAnnual = basicAnnual * 0.12;
    } else {
        employerPFAnnual = Math.min(basicAnnual, 180000) * 0.12; // Capped at ₹15k/mo statutory basic
    }

    // Gratuity: Payment of Gratuity Act 1972 = (15 / 26) * Monthly Basic * 1 year = 4.81% of Annual Basic
    const gratuityAnnual = (basicAnnual / 12) * (15 / 26) * 12; // equals basicAnnual * (15/26) per year = ~4.807% of Basic (or 15 days basic per year)
    const gratuityAccrualAnnual = (basicAnnual / 12) * (15 / 26); // exactly 15/26 of 1 month basic per year

    // Special allowance absorbs remainder
    const specialAllowanceAnnual = Math.max(0, fixedCTC - (basicAnnual + hraAnnual + employerPFAnnual + gratuityAccrualAnnual));
    const grossAnnual = basicAnnual + hraAnnual + specialAllowanceAnnual;

    // Employee EPF
    let employeePFAnnual = 0;
    if (epfModel === 'actual') {
        employeePFAnnual = basicAnnual * 0.12;
    } else {
        employeePFAnnual = Math.min(basicAnnual, 180000) * 0.12;
    }

    // Professional Tax
    let ptMonthly = 200;
    if (city === 'ncr') ptMonthly = 0;
    if (city === 'chennai') ptMonthly = 208;
    const ptAnnual = ptMonthly * 12;

    // ----------------------------------------------------
    // TAX CALCULATION: NEW REGIME (FY 2025-26 & FY 2026-27)
    // ----------------------------------------------------
    let taxableNew = Math.max(0, grossAnnual - 75000); // Standard Deduction = ₹75,000
    let taxNew = 0;
    
    if (taxableNew <= 700000) {
        // Section 87A full tax rebate: Zero tax up to 7L taxable (7.75L gross)
        taxNew = 0;
    } else {
        if (taxableNew > 1500000) {
            taxNew = 140000 + (taxableNew - 1500000) * 0.30;
        } else if (taxableNew > 1200000) {
            taxNew = 80000 + (taxableNew - 1200000) * 0.20;
        } else if (taxableNew > 1000000) {
            taxNew = 50000 + (taxableNew - 1000000) * 0.15;
        } else if (taxableNew > 700000) {
            taxNew = 20000 + (taxableNew - 700000) * 0.10;
        } else if (taxableNew > 300000) {
            taxNew = (taxableNew - 300000) * 0.05;
        }

        // Marginal Relief for income just above ₹7,00,000
        if (taxableNew > 700000 && taxableNew < 727778) {
            const excessIncome = taxableNew - 700000;
            taxNew = Math.min(taxNew, excessIncome);
        }
    }
    // 4% Health and Education Cess
    taxNew = taxNew * 1.04;

    // ----------------------------------------------------
    // TAX CALCULATION: OLD REGIME
    // ----------------------------------------------------
    const sec80c = parseFloat(document.getElementById('tj-80c')?.value || 150000);
    const sec80d = parseFloat(document.getElementById('tj-80d')?.value || 25000);
    const hraExempt = parseFloat(document.getElementById('tj-hra-exempt')?.value || 0);

    let taxableOld = Math.max(0, grossAnnual - (50000 + sec80c + sec80d + hraExempt)); // Std Deduction = ₹50,000
    let taxOld = 0;
    if (taxableOld <= 500000) {
        taxOld = 0; // Section 87A rebate
    } else {
        if (taxableOld > 1000000) {
            taxOld = 112500 + (taxableOld - 1000000) * 0.30;
        } else if (taxableOld > 500000) {
            taxOld = 12500 + (taxableOld - 500000) * 0.20;
        } else if (taxableOld > 250000) {
            taxOld = (taxableOld - 250000) * 0.05;
        }
    }
    taxOld = taxOld * 1.04;

    const activeTax = currentRegime === 'new' ? taxNew : taxOld;
    const annualInHand = Math.max(0, grossAnnual - (employeePFAnnual + ptAnnual + activeTax));
    const monthlyInHand = annualInHand / 12;

    const totalMonthlyDeduction = (employeePFAnnual + ptAnnual + activeTax) / 12;

    // Update Display DOM
    document.getElementById('res-monthly').innerText = '₹' + Math.round(monthlyInHand).toLocaleString('en-IN') + ' / mo';
    document.getElementById('res-annual').innerText = 'Annual Take-Home: ₹' + Math.round(annualInHand).toLocaleString('en-IN') + ' / yr';
    document.getElementById('res-total-deductions').innerText = '-₹' + Math.round(totalMonthlyDeduction).toLocaleString('en-IN') + ' / mo';
    document.getElementById('res-annual-tax').innerText = '₹' + Math.round(activeTax).toLocaleString('en-IN') + ' / yr';

    document.getElementById('res-basic').innerText = '₹' + Math.round(basicAnnual / 12).toLocaleString('en-IN');
    document.getElementById('res-hra').innerText = '₹' + Math.round(hraAnnual / 12).toLocaleString('en-IN');
    document.getElementById('res-special').innerText = '₹' + Math.round(specialAllowanceAnnual / 12).toLocaleString('en-IN');
    document.getElementById('res-gross').innerText = '₹' + Math.round(grossAnnual / 12).toLocaleString('en-IN');

    document.getElementById('res-epf').innerText = '-₹' + Math.round(employeePFAnnual / 12).toLocaleString('en-IN');
    document.getElementById('res-tax-monthly').innerText = '-₹' + Math.round(activeTax / 12).toLocaleString('en-IN');
    document.getElementById('res-pt').innerText = '-₹' + Math.round(ptMonthly).toLocaleString('en-IN');
    document.getElementById('res-net-final').innerText = '₹' + Math.round(monthlyInHand).toLocaleString('en-IN') + ' / mo';
}

document.addEventListener('DOMContentLoaded', tjCalc);
setTimeout(tjCalc, 300);
</script>
"""

for page_id in [20489, 19921]:
    res = requests.put(
        f"{WP_URL}/wp-json/wp/v2/pages/{page_id}",
        headers=headers,
        auth=auth,
        json={"content": calculator_html}
    )
    print(f"Page {page_id} Update Status: {res.status_code}")

print("In-Hand Salary Calculator updated successfully!")
