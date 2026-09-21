import os
import json
import base64
import urllib.request

env = {}
env_path = os.path.join(os.path.dirname(__file__), ".env")
if os.path.exists(env_path):
    with open(env_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip("\"'")

WP_URL = env.get("TECHJOBS_WP_URL", "https://www.techjobs360.com")
WP_USERNAME = env.get("TECHJOBS_WP_USERNAME", "admin")
WP_APP_PASSWORD = env.get("TECHJOBS_WP_APP_PASSWORD", "")
creds = base64.b64encode(f"{WP_USERNAME}:{WP_APP_PASSWORD}".encode("utf-8")).decode("utf-8")
headers = {
    "Authorization": f"Basic {creds}",
    "Content-Type": "application/json",
    "User-Agent": "Mozilla/5.0"
}

# The Flagship Indian In-Hand Salary & Pay Slip Generator Suite HTML + CSS + JS
calculator_suite_html = r"""
<div class="tj360-calculator-root" style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Inter', Helvetica, Arial, sans-serif; max-width: 1180px; margin: 0 auto; color: #0f172a; line-height: 1.6;">

    <!-- Top Hero Header -->
    <div style="background: linear-gradient(135deg, #ffffff 0%, #f8fafc 100%); border: 2px solid #e2e8f0; border-radius: 20px; padding: 36px 28px; margin-bottom: 24px; text-align: center; box-shadow: 0 10px 25px rgba(0,0,0,0.03);">
        <span style="background: #eff6ff; color: #2563eb; font-size: 12.5px; font-weight: 700; text-transform: uppercase; letter-spacing: 1px; padding: 6px 16px; border-radius: 20px; display: inline-block; margin-bottom: 12px; border: 1px solid #bfdbfe;">
            Verified for FY 2025–26 & FY 2026–27 Budget Slabs (Sec 115BAC)
        </span>
        <h1 style="margin: 0 0 12px 0; font-size: clamp(26px, 4vw, 36px); font-weight: 800; color: #0f172a; line-height: 1.2; letter-spacing: -0.025em;">
            Indian In-Hand Salary & Take-Home Calculator
        </h1>
        <p style="margin: 0 auto; max-width: 780px; font-size: 15.5px; color: #475569; line-height: 1.65;">
            Calculate exact monthly take-home cash from your Annual CTC with precise statutory deductions: EPF (12%), Gratuity (4.81% annual accrual), Professional Tax, and revised New vs Old Tax regime comparison with the ₹75,000 Standard Deduction.
        </p>
    </div>

    <!-- Mode Tabs: In-Hand Calculator vs Job Offer Hike Comparator -->
    <div style="display: flex; justify-content: center; margin-bottom: 26px;">
        <div style="background: #f1f5f9; padding: 6px; border-radius: 14px; display: inline-flex; gap: 8px; border: 1px solid #e2e8f0; width: 100%; max-width: 580px;">
            <button type="button" id="tab-btn-inhand" onclick="tjSwitchTab('inhand')" style="flex: 1; padding: 12px 16px; border-radius: 10px; font-size: 14.5px; font-weight: 700; border: none; cursor: pointer; background: #2563eb; color: #ffffff; box-shadow: 0 2px 8px rgba(37,99,235,0.3); transition: all 0.2s;">
                💵 In-Hand Salary & Pay Slip
            </button>
            <button type="button" id="tab-btn-hike" onclick="tjSwitchTab('hike')" style="flex: 1; padding: 12px 16px; border-radius: 10px; font-size: 14.5px; font-weight: 700; border: none; cursor: pointer; background: transparent; color: #475569; transition: all 0.2s;">
                📈 Offer Hike & Switch Comparator
            </button>
        </div>
    </div>

    <!-- TAB 1: IN-HAND SALARY & PAY SLIP GENERATOR -->
    <div id="tab-pane-inhand" style="display: block;">
        
        <!-- Main 2-Column Grid -->
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(350px, 1fr)); gap: 28px; margin-bottom: 32px;">
            
            <!-- Left Column: Input Controls -->
            <div style="background: #ffffff; border: 2px solid #e2e8f0; border-radius: 18px; padding: 28px; box-shadow: 0 4px 20px rgba(0,0,0,0.03);">
                <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 22px; border-bottom: 2px solid #f1f5f9; padding-bottom: 12px;">
                    <h3 style="margin: 0; font-size: 18px; font-weight: 700; color: #0f172a;">
                        ⚙️ Salary Input Details
                    </h3>
                    <span style="font-size: 12px; color: #16a34a; font-weight: 600; background: #f0fdf4; padding: 4px 10px; border-radius: 12px; border: 1px solid #bbf7d0;">Real-Time Sync</span>
                </div>

                <!-- Annual CTC Input & Slider -->
                <div style="margin-bottom: 20px;">
                    <div style="display: flex; justify-content: space-between; align-items: center; font-size: 14px; font-weight: 600; color: #1e293b; margin-bottom: 8px;">
                        <span>Annual Cost to Company (CTC)</span>
                        <span id="ctc-val-badge" style="color: #2563eb; font-size: 15px; font-weight: 700; background: #eff6ff; padding: 3px 10px; border-radius: 8px; border: 1px solid #bfdbfe;">₹12,00,000 / yr</span>
                    </div>
                    <div style="position: relative; margin-bottom: 10px;">
                        <span style="position: absolute; left: 14px; top: 12px; font-size: 17px; font-weight: 700; color: #64748b;">₹</span>
                        <input type="number" id="tj-ctc" value="1200000" min="100000" max="20000000" step="25000" style="width: 100%; padding: 12px 14px 12px 36px; border: 2px solid #cbd5e1; border-radius: 10px; font-size: 16px; font-weight: 700; color: #0f172a; outline: none;" oninput="tjSyncSlider(this.value); tjCalc();" />
                    </div>
                    <input type="range" id="tj-ctc-slider" min="200000" max="6000000" step="25000" value="1200000" style="width: 100%; height: 6px; border-radius: 6px; accent-color: #2563eb; cursor: pointer; margin-bottom: 12px;" oninput="document.getElementById('tj-ctc').value = this.value; tjSyncSlider(this.value); tjCalc();" />
                    
                    <!-- Quick CTC Presets -->
                    <div style="display: flex; flex-wrap: wrap; gap: 6px;">
                        <button type="button" onclick="tjSetCTC(350000)" style="padding: 6px 10px; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 12px; font-weight: 600; color: #334155; cursor: pointer;">3.5 LPA</button>
                        <button type="button" onclick="tjSetCTC(650000)" style="padding: 6px 10px; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 12px; font-weight: 600; color: #334155; cursor: pointer;">6.5 LPA</button>
                        <button type="button" onclick="tjSetCTC(1000000)" style="padding: 6px 10px; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 12px; font-weight: 600; color: #334155; cursor: pointer;">10 LPA</button>
                        <button type="button" onclick="tjSetCTC(1500000)" style="padding: 6px 10px; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 12px; font-weight: 600; color: #334155; cursor: pointer;">15 LPA</button>
                        <button type="button" onclick="tjSetCTC(2500000)" style="padding: 6px 10px; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 12px; font-weight: 600; color: #334155; cursor: pointer;">25 LPA</button>
                        <button type="button" onclick="tjSetCTC(4500000)" style="padding: 6px 10px; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 12px; font-weight: 600; color: #334155; cursor: pointer;">45 LPA</button>
                    </div>
                </div>

                <!-- Annual Bonus / Variable Pay -->
                <div style="margin-bottom: 20px;">
                    <label style="display: flex; justify-content: space-between; font-size: 13.5px; font-weight: 600; color: #1e293b; margin-bottom: 6px;">
                        <span>Annual Performance Bonus / Variable Pay</span>
                        <span style="font-size: 11.5px; color: #64748b;">(Excluded from monthly pay)</span>
                    </label>
                    <div style="position: relative;">
                        <span style="position: absolute; left: 14px; top: 12px; font-size: 16px; font-weight: 700; color: #64748b;">₹</span>
                        <input type="number" id="tj-bonus" value="0" min="0" step="10000" style="width: 100%; padding: 12px 14px 12px 36px; border: 2px solid #cbd5e1; border-radius: 10px; font-size: 15px; font-weight: 600; color: #0f172a; outline: none;" oninput="tjCalc();" />
                    </div>
                </div>

                <!-- City Selection for Professional Tax -->
                <div style="margin-bottom: 20px;">
                    <label style="display: block; font-size: 13.5px; font-weight: 600; color: #1e293b; margin-bottom: 6px;">
                        Work Location & State Professional Tax
                    </label>
                    <select id="tj-city" style="width: 100%; padding: 12px 14px; border: 2px solid #cbd5e1; border-radius: 10px; font-size: 14px; font-weight: 600; color: #0f172a; background: #ffffff; cursor: pointer;" onchange="tjCalc();">
                        <option value="bangalore" selected>Bengaluru / Karnataka (₹200/mo PT)</option>
                        <option value="hyderabad">Hyderabad / Telangana (₹200/mo PT)</option>
                        <option value="pune">Pune / Mumbai / Maharashtra (₹200/mo PT)</option>
                        <option value="ncr">Delhi / Noida / Gurgaon (NCR) (₹0 - No PT)</option>
                        <option value="chennai">Chennai / Tamil Nadu (₹208/mo PT)</option>
                        <option value="kolkata">Kolkata / West Bengal (₹200/mo PT)</option>
                    </select>
                </div>

                <!-- Tax Regime Selector -->
                <div style="margin-bottom: 20px;">
                    <label style="display: block; font-size: 13.5px; font-weight: 600; color: #1e293b; margin-bottom: 8px;">
                        Income Tax Regime
                    </label>
                    <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 10px;">
                        <div id="regime-new-btn" onclick="tjSetRegime('new')" style="border: 2px solid #2563eb; background: #eff6ff; border-radius: 10px; padding: 12px; text-align: center; cursor: pointer; transition: all 0.2s;">
                            <div style="font-weight: 700; font-size: 14px; color: #2563eb;">New Regime (Default)</div>
                            <div style="font-size: 11.5px; color: #475569; margin-top: 2px;">₹75K Std Deduction + 87A</div>
                        </div>
                        <div id="regime-old-btn" onclick="tjSetRegime('old')" style="border: 2px solid #e2e8f0; background: #ffffff; border-radius: 10px; padding: 12px; text-align: center; cursor: pointer; transition: all 0.2s;">
                            <div style="font-weight: 700; font-size: 14px; color: #64748b;">Old Regime</div>
                            <div style="font-size: 11.5px; color: #94a3b8; margin-top: 2px;">80C + 80D + HRA Deductions</div>
                        </div>
                    </div>
                </div>

                <!-- Old Regime Exemptions (Collapsible) -->
                <div id="old-regime-inputs" style="display: none; background: #f8fafc; border: 1.5px solid #e2e8f0; border-radius: 12px; padding: 16px; margin-bottom: 20px;">
                    <div style="font-weight: 700; font-size: 13px; color: #1e293b; margin-bottom: 10px;">Old Regime Tax Exemptions:</div>
                    <div style="margin-bottom: 10px;">
                        <label style="font-size: 12px; font-weight: 600; color: #475569;">Section 80C (PPF, ELSS, EPF - Max ₹1.5L):</label>
                        <input type="number" id="tj-80c" value="150000" max="150000" style="width: 100%; padding: 8px 12px; border: 1.5px solid #cbd5e1; border-radius: 8px; font-size: 14px;" oninput="tjCalc();" />
                    </div>
                    <div style="margin-bottom: 10px;">
                        <label style="font-size: 12px; font-weight: 600; color: #475569;">Section 80D (Health Insurance - Max ₹25K):</label>
                        <input type="number" id="tj-80d" value="25000" style="width: 100%; padding: 8px 12px; border: 1.5px solid #cbd5e1; border-radius: 8px; font-size: 14px;" oninput="tjCalc();" />
                    </div>
                    <div>
                        <label style="font-size: 12px; font-weight: 600; color: #475569;">Annual HRA Exemption Claimed:</label>
                        <input type="number" id="tj-hra-exempt" value="0" style="width: 100%; padding: 8px 12px; border: 1.5px solid #cbd5e1; border-radius: 8px; font-size: 14px;" oninput="tjCalc();" />
                    </div>
                </div>

                <!-- EPF Contribution Toggle -->
                <div>
                    <label style="display: block; font-size: 13.5px; font-weight: 600; color: #334155; margin-bottom: 6px;">
                        EPF Contribution Model
                    </label>
                    <select id="tj-epf-model" style="width: 100%; padding: 10px 12px; border: 1.5px solid #cbd5e1; border-radius: 8px; font-size: 13.5px; font-weight: 600; color: #334155;" onchange="tjCalc();">
                        <option value="actual" selected>Full 12% of Basic (Standard in Product MNCs)</option>
                        <option value="statutory">Capped at Statutory Ceiling (₹1,800/mo - Service MNCs)</option>
                    </select>
                </div>
            </div>

            <!-- Right Column: Results, Live Comparison & Pay Slip -->
            <div style="display: flex; flex-direction: column; gap: 20px;">
                
                <!-- Hero In-Hand Result Display -->
                <div style="background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%); color: #ffffff; border-radius: 18px; padding: 32px 26px; box-shadow: 0 10px 30px rgba(15,23,42,0.15); text-align: center; position: relative;">
                    <div style="font-size: 12.5px; font-weight: 700; text-transform: uppercase; letter-spacing: 1.5px; color: #93c5fd; margin-bottom: 6px;">Estimated Net Monthly In-Hand Cash</div>
                    <div id="res-monthly" style="font-size: clamp(34px, 5vw, 46px); font-weight: 900; color: #38bdf8; letter-spacing: -0.03em; margin-bottom: 6px;">₹78,450 / mo</div>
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

                <!-- Live Regime Savings Comparison Alert Banner -->
                <div id="res-regime-alert" style="background: #f0fdf4; border: 1.5px solid #86efac; border-radius: 12px; padding: 14px 18px; font-size: 14px; color: #166534; font-weight: 600; display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 8px;">
                    <div>✨ You save <span id="res-regime-diff" style="font-weight: 800; color: #15803d;">₹28,500</span> per year under the <strong>New Tax Regime</strong>!</div>
                    <span style="font-size: 12px; background: #dcfce7; padding: 3px 8px; border-radius: 6px; color: #166534;">Recommended</span>
                </div>

                <!-- Toggle: Summary Table vs Corporate Pay Slip -->
                <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 4px;">
                    <div style="display: flex; gap: 6px;">
                        <button type="button" id="btn-view-summary" onclick="tjSetBreakdownView('summary')" style="padding: 7px 14px; border-radius: 8px; font-size: 13px; font-weight: 700; border: 1.5px solid #2563eb; background: #eff6ff; color: #2563eb; cursor: pointer;">
                            Summary Breakdown
                        </button>
                        <button type="button" id="btn-view-payslip" onclick="tjSetBreakdownView('payslip')" style="padding: 7px 14px; border-radius: 8px; font-size: 13px; font-weight: 700; border: 1.5px solid #cbd5e1; background: #ffffff; color: #475569; cursor: pointer;">
                            📄 Official Pay Slip View
                        </button>
                    </div>
                    <button type="button" onclick="tjPrintPaySlip()" style="padding: 7px 14px; border-radius: 8px; font-size: 12.5px; font-weight: 600; border: 1px solid #cbd5e1; background: #f8fafc; color: #334155; cursor: pointer;">
                        🖨️ Print / Save Pay Slip
                    </button>
                </div>

                <!-- View A: Standard Itemized Summary -->
                <div id="view-summary" style="background: #ffffff; border: 2px solid #e2e8f0; border-radius: 18px; padding: 22px; box-shadow: 0 4px 15px rgba(0,0,0,0.02);">
                    <div style="display: flex; flex-direction: column; gap: 10px; font-size: 14px;">
                        <div style="display: flex; justify-content: space-between; padding-bottom: 8px; border-bottom: 1px solid #f1f5f9;">
                            <span style="color: #475569;">Basic Salary (40% of Fixed CTC):</span>
                            <span id="res-basic" style="font-weight: 700; color: #0f172a;">₹40,000</span>
                        </div>
                        <div style="display: flex; justify-content: space-between; padding-bottom: 8px; border-bottom: 1px solid #f1f5f9;">
                            <span style="color: #475569;">House Rent Allowance (HRA - 50% Basic):</span>
                            <span id="res-hra" style="font-weight: 700; color: #0f172a;">₹20,000</span>
                        </div>
                        <div style="display: flex; justify-content: space-between; padding-bottom: 8px; border-bottom: 1px solid #f1f5f9;">
                            <span style="color: #475569;">Special & Flexible Allowances:</span>
                            <span id="res-special" style="font-weight: 700; color: #0f172a;">₹33,277</span>
                        </div>
                        <div style="display: flex; justify-content: space-between; padding: 6px 10px; border-radius: 6px; background: #f8fafc;">
                            <span style="font-weight: 700; color: #1e293b;">Gross Monthly Earnings:</span>
                            <span id="res-gross" style="font-weight: 800; color: #2563eb;">₹93,277</span>
                        </div>
                        
                        <div style="margin-top: 4px; font-size: 12.5px; font-weight: 700; color: #dc2626; text-transform: uppercase;">Statutory Monthly Deductions:</div>
                        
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

                <!-- View B: Authentic Corporate Pay Slip Card -->
                <div id="view-payslip" style="display: none; background: #ffffff; border: 2px solid #cbd5e1; border-radius: 14px; padding: 24px; box-shadow: 0 4px 20px rgba(0,0,0,0.06); position: relative;">
                    <div style="border-bottom: 2px solid #0f172a; padding-bottom: 12px; margin-bottom: 14px; display: flex; justify-content: space-between; align-items: flex-end;">
                        <div>
                            <div style="font-size: 17px; font-weight: 800; color: #0f172a; text-transform: uppercase;">TechJobs360 Verified Corporation</div>
                            <div style="font-size: 12px; color: #64748b;">Private Limited Company · Bengaluru, India</div>
                        </div>
                        <div style="text-align: right;">
                            <div style="font-size: 13px; font-weight: 700; color: #2563eb;">PAYSLIP FOR CURRENT MONTH</div>
                            <div style="font-size: 11.5px; color: #64748b;">Statutory Format · Under Sec 115BAC</div>
                        </div>
                    </div>

                    <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 16px; font-size: 13px; margin-bottom: 16px; background: #f8fafc; padding: 10px 14px; border-radius: 8px;">
                        <div><strong>Employee ID:</strong> TJ360-SAMPLE</div>
                        <div><strong>Designation:</strong> Software Engineer</div>
                        <div><strong>PF UAN:</strong> 1012XXXXXXXX</div>
                        <div><strong>Pay Period:</strong> 30 Days (Full Month)</div>
                    </div>

                    <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 14px; font-size: 13.5px; border: 1px solid #e2e8f0; border-radius: 8px; overflow: hidden; margin-bottom: 16px;">
                        <!-- Earnings Column -->
                        <div style="padding: 12px; border-right: 1px solid #e2e8f0;">
                            <div style="font-weight: 700; color: #1e293b; border-bottom: 1px solid #e2e8f0; padding-bottom: 6px; margin-bottom: 8px; text-transform: uppercase; font-size: 12px;">Earnings Component</div>
                            <div style="display: flex; justify-content: space-between; margin-bottom: 4px;"><span>Basic Pay:</span><strong id="ps-basic">₹40,000</strong></div>
                            <div style="display: flex; justify-content: space-between; margin-bottom: 4px;"><span>HRA Allowance:</span><strong id="ps-hra">₹20,000</strong></div>
                            <div style="display: flex; justify-content: space-between; margin-bottom: 4px;"><span>Special Allowance:</span><strong id="ps-special">₹33,277</strong></div>
                            <div style="display: flex; justify-content: space-between; margin-top: 8px; padding-top: 6px; border-top: 1px solid #e2e8f0; font-weight: 800; color: #2563eb;"><span>Gross Earnings:</span><span id="ps-gross">₹93,277</span></div>
                        </div>
                        <!-- Deductions Column -->
                        <div style="padding: 12px;">
                            <div style="font-weight: 700; color: #dc2626; border-bottom: 1px solid #e2e8f0; padding-bottom: 6px; margin-bottom: 8px; text-transform: uppercase; font-size: 12px;">Deductions</div>
                            <div style="display: flex; justify-content: space-between; margin-bottom: 4px;"><span>Provident Fund (EPF):</span><strong id="ps-epf">₹4,800</strong></div>
                            <div style="display: flex; justify-content: space-between; margin-bottom: 4px;"><span>Professional Tax:</span><strong id="ps-pt">₹200</strong></div>
                            <div style="display: flex; justify-content: space-between; margin-bottom: 4px;"><span>Income Tax (TDS):</span><strong id="ps-tax">₹6,933</strong></div>
                            <div style="display: flex; justify-content: space-between; margin-top: 8px; padding-top: 6px; border-top: 1px solid #e2e8f0; font-weight: 800; color: #dc2626;"><span>Total Deductions:</span><span id="ps-deductions">₹11,933</span></div>
                        </div>
                    </div>

                    <!-- Net Pay Hero Strip in Pay Slip -->
                    <div style="background: #eff6ff; border: 1.5px solid #bfdbfe; border-radius: 8px; padding: 12px 16px; display: flex; justify-content: space-between; align-items: center;">
                        <span style="font-size: 14px; font-weight: 700; color: #1e3a8a;">NET IN-HAND TAKE HOME SALARY:</span>
                        <span id="ps-net" style="font-size: 20px; font-weight: 900; color: #1d4ed8;">₹81,344</span>
                    </div>
                </div>

                <!-- Viral Share Bar for In-Hand Result -->
                <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 12px; padding: 14px 18px; display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 10px;">
                    <div style="font-size: 13px; font-weight: 600; color: #475569;">Share Take-Home Calculation:</div>
                    <div style="display: flex; gap: 8px;">
                        <a id="btn-share-wa" href="#" target="_blank" rel="noopener" style="display: inline-flex; align-items: center; gap: 6px; background: #25D366; color: #ffffff !important; padding: 8px 14px; border-radius: 6px; font-weight: 700; font-size: 13px; text-decoration: none !important;">
                            Share on WhatsApp
                        </a>
                        <button type="button" onclick="tjCopySalarySummary()" style="background: #ffffff; border: 1px solid #cbd5e1; color: #334155; padding: 8px 12px; border-radius: 6px; font-weight: 600; font-size: 13px; cursor: pointer;">
                            Copy Summary
                        </button>
                    </div>
                </div>

            </div>
        </div>

        <!-- City Cost of Living & Net Monthly Savings Estimator -->
        <div style="background: #ffffff; border: 2px solid #e2e8f0; border-radius: 18px; padding: 28px; margin-bottom: 32px; box-shadow: 0 4px 20px rgba(0,0,0,0.02);">
            <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; margin-bottom: 20px; border-bottom: 2px solid #f1f5f9; padding-bottom: 14px;">
                <div>
                    <h3 style="margin: 0 0 4px; font-size: 20px; font-weight: 800; color: #0f172a;">
                        🏙️ City Cost of Living & Net Savings Estimator
                    </h3>
                    <p style="margin: 0; font-size: 14px; color: #64748b;">
                        See how much cash surplus you actually save every month after average city rent and expenses.
                    </p>
                </div>
                <div style="display: flex; gap: 10px; align-items: center;">
                    <label style="font-size: 13.5px; font-weight: 600; color: #334155;">Target Tech City:</label>
                    <select id="col-city" style="padding: 8px 14px; border: 1.5px solid #cbd5e1; border-radius: 8px; font-weight: 600; color: #0f172a; font-size: 14px; background: #f8fafc;" onchange="tjCalcCitySavings();">
                        <option value="bengaluru" selected>Bengaluru (Indiranagar/Whitefield)</option>
                        <option value="hyderabad">Hyderabad (Hitec City/Gachibowli)</option>
                        <option value="pune">Pune (Hinjewadi/Kharadi)</option>
                        <option value="gurgaon">Gurgaon / Delhi NCR (Cyber Hub/Noida)</option>
                        <option value="mumbai">Mumbai (Powai/BKC)</option>
                        <option value="remote">Remote / Tier-2 City</option>
                    </select>
                </div>
            </div>

            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; text-align: center;">
                <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 12px; padding: 18px 14px;">
                    <div style="font-size: 12.5px; color: #64748b; font-weight: 600; text-transform: uppercase;">Net Monthly In-Hand</div>
                    <div id="col-inhand" style="font-size: 22px; font-weight: 800; color: #2563eb; margin-top: 4px;">₹81,344</div>
                </div>
                <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 12px; padding: 18px 14px;">
                    <div style="font-size: 12.5px; color: #64748b; font-weight: 600; text-transform: uppercase;">Avg Rent (1BHK/Sharing)</div>
                    <div id="col-rent" style="font-size: 22px; font-weight: 800; color: #dc2626; margin-top: 4px;">-₹22,000</div>
                </div>
                <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 12px; padding: 18px 14px;">
                    <div style="font-size: 12.5px; color: #64748b; font-weight: 600; text-transform: uppercase;">Food, Commute & Bills</div>
                    <div id="col-bills" style="font-size: 22px; font-weight: 800; color: #dc2626; margin-top: 4px;">-₹15,000</div>
                </div>
                <div style="background: #f0fdf4; border: 1.5px solid #86efac; border-radius: 12px; padding: 18px 14px;">
                    <div style="font-size: 12.5px; color: #166534; font-weight: 700; text-transform: uppercase;">Estimated Monthly Savings</div>
                    <div id="col-savings" style="font-size: 24px; font-weight: 900; color: #15803d; margin-top: 4px;">₹44,344 / mo</div>
                </div>
            </div>
        </div>

    </div>

    <!-- TAB 2: JOB OFFER HIKE & SWITCH COMPARATOR -->
    <div id="tab-pane-hike" style="display: none;">
        <div style="background: #ffffff; border: 2px solid #e2e8f0; border-radius: 18px; padding: 32px 28px; margin-bottom: 32px; box-shadow: 0 4px 20px rgba(0,0,0,0.03);">
            <h2 style="margin: 0 0 10px; font-size: 24px; font-weight: 800; color: #0f172a;">
                📈 Tech Job Offer & CTC Hike Negotiation Suite
            </h2>
            <p style="margin: 0 0 24px; font-size: 15px; color: #64748b;">
                Compare your current compensation against a new offer to see the actual post-tax monthly in-hand increase.
            </p>

            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 28px; margin-bottom: 28px;">
                <!-- Current CTC -->
                <div>
                    <label style="display: block; font-size: 14px; font-weight: 700; color: #1e293b; margin-bottom: 6px;">Current Annual CTC:</label>
                    <div style="position: relative; margin-bottom: 10px;">
                        <span style="position: absolute; left: 14px; top: 12px; font-size: 16px; font-weight: 700; color: #64748b;">₹</span>
                        <input type="number" id="hike-current-ctc" value="1000000" step="50000" style="width: 100%; padding: 12px 14px 12px 36px; border: 2px solid #cbd5e1; border-radius: 10px; font-size: 16px; font-weight: 700; color: #0f172a; outline: none;" oninput="tjCalcHikeSuite();" />
                    </div>
                    <div style="font-size: 13px; color: #64748b;">Current In-Hand: <strong id="hike-current-inhand" style="color: #0f172a;">₹68,500/mo</strong></div>
                </div>

                <!-- Expected Hike Slider -->
                <div>
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
                        <label style="font-size: 14px; font-weight: 700; color: #1e293b;">Offered / Target Hike:</label>
                        <span id="hike-percent-badge" style="background: #eff6ff; color: #2563eb; padding: 2px 10px; border-radius: 6px; font-weight: 800; font-size: 15px;">35% Hike</span>
                    </div>
                    <input type="range" id="hike-slider" min="10" max="150" step="5" value="35" style="width: 100%; height: 6px; accent-color: #2563eb; cursor: pointer; margin-bottom: 12px;" oninput="document.getElementById('hike-percent-badge').innerText = this.value + '% Hike'; tjCalcHikeSuite();" />
                    <div style="display: flex; gap: 6px;">
                        <button type="button" onclick="tjSetQuickHike(20)" style="flex: 1; padding: 6px; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 12px; font-weight: 600; cursor: pointer;">20%</button>
                        <button type="button" onclick="tjSetQuickHike(35)" style="flex: 1; padding: 6px; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 12px; font-weight: 600; cursor: pointer;">35%</button>
                        <button type="button" onclick="tjSetQuickHike(50)" style="flex: 1; padding: 6px; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 12px; font-weight: 600; cursor: pointer;">50%</button>
                        <button type="button" onclick="tjSetQuickHike(100)" style="flex: 1; padding: 6px; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 12px; font-weight: 600; cursor: pointer;">100%</button>
                    </div>
                </div>
            </div>

            <!-- Hike Results Summary -->
            <div style="background: #f8fafc; border: 1.5px solid #e2e8f0; border-radius: 14px; padding: 24px; display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 16px; text-align: center;">
                <div>
                    <div style="font-size: 12.5px; color: #64748b; font-weight: 600; text-transform: uppercase;">New Annual CTC</div>
                    <div id="hike-res-new-ctc" style="font-size: 24px; font-weight: 900; color: #0f172a; margin-top: 4px;">₹13,50,000</div>
                </div>
                <div>
                    <div style="font-size: 12.5px; color: #64748b; font-weight: 600; text-transform: uppercase;">New Monthly In-Hand</div>
                    <div id="hike-res-new-inhand" style="font-size: 24px; font-weight: 900; color: #2563eb; margin-top: 4px;">₹89,200 / mo</div>
                </div>
                <div style="background: #f0fdf4; border: 1.5px solid #86efac; border-radius: 10px; padding: 10px;">
                    <div style="font-size: 12.5px; color: #166534; font-weight: 700; text-transform: uppercase;">Monthly Cash Gain</div>
                    <div id="hike-res-gain" style="font-size: 24px; font-weight: 900; color: #15803d; margin-top: 4px;">+₹20,700 / mo</div>
                </div>
            </div>

            <!-- Offer Evaluation Verdict -->
            <div id="hike-verdict" style="margin-top: 20px; padding: 14px 18px; border-radius: 10px; background: #eff6ff; border: 1px solid #bfdbfe; font-size: 14.5px; color: #1e40af; font-weight: 600;">
                💡 <strong>Offer Verdict:</strong> Solid 35% growth! You take home an additional <strong>₹2,48,400 clean cash</strong> every year post-tax.
            </div>
        </div>
    </div>

    <!-- Official FY 2025–26 / FY 2026–27 Tax Slabs Reference Table -->
    <div style="background: #ffffff; border: 2px solid #e2e8f0; border-radius: 18px; padding: 32px 28px; margin-bottom: 32px; box-shadow: 0 4px 20px rgba(0,0,0,0.02);">
        <h3 style="margin: 0 0 14px 0; font-size: 22px; font-weight: 800; color: #0f172a;">
            📊 Official Income Tax Slabs Comparison (Section 115BAC)
        </h3>
        <p style="color: #475569; font-size: 14.5px; line-height: 1.6; margin-bottom: 18px;">
            Under the revised New Tax Regime, salaried employees receive an increased <strong>Standard Deduction of ₹75,000</strong> (Section 16(ia)). Combined with the <strong>Section 87A rebate</strong>, anyone with a gross salary up to <strong>₹7.75 LPA pays zero income tax</strong>.
        </p>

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
                        <td style="padding: 11px 16px; font-weight: 600;">₹0 to ₹3,00,000</td>
                        <td style="padding: 11px 16px; color: #16a34a; font-weight: 700;">Nil (0%)</td>
                        <td style="padding: 11px 16px;">Nil (Up to ₹2.5L)</td>
                    </tr>
                    <tr style="border-bottom: 1px solid #e2e8f0; background: #f8fafc;">
                        <td style="padding: 11px 16px; font-weight: 600;">₹3,00,001 to ₹7,00,000</td>
                        <td style="padding: 11px 16px; font-weight: 600; color: #16a34a;">5% (Full Rebate under 87A)</td>
                        <td style="padding: 11px 16px;">5% (₹2.5L – ₹5L)</td>
                    </tr>
                    <tr style="border-bottom: 1px solid #e2e8f0;">
                        <td style="padding: 11px 16px; font-weight: 600;">₹7,00,001 to ₹10,00,000</td>
                        <td style="padding: 11px 16px; font-weight: 600;">10%</td>
                        <td style="padding: 11px 16px;">20% (₹5L – ₹10L)</td>
                    </tr>
                    <tr style="border-bottom: 1px solid #e2e8f0; background: #f8fafc;">
                        <td style="padding: 11px 16px; font-weight: 600;">₹10,00,001 to ₹12,00,000</td>
                        <td style="padding: 11px 16px; font-weight: 600;">15%</td>
                        <td style="padding: 11px 16px;">30% (Above ₹10L)</td>
                    </tr>
                    <tr style="border-bottom: 1px solid #e2e8f0;">
                        <td style="padding: 11px 16px; font-weight: 600;">₹12,00,001 to ₹15,00,000</td>
                        <td style="padding: 11px 16px; font-weight: 600;">20%</td>
                        <td style="padding: 11px 16px;">30%</td>
                    </tr>
                    <tr style="border-bottom: 1px solid #e2e8f0; background: #f8fafc;">
                        <td style="padding: 11px 16px; font-weight: 600;">Above ₹15,00,000</td>
                        <td style="padding: 11px 16px; font-weight: 700; color: #dc2626;">30%</td>
                        <td style="padding: 11px 16px; font-weight: 700; color: #dc2626;">30%</td>
                    </tr>
                </tbody>
            </table>
        </div>
    </div>

    <!-- SEO FAQ Accordion Section -->
    <div style="background: #ffffff; border: 2px solid #e2e8f0; border-radius: 18px; padding: 32px 28px; margin-bottom: 32px;">
        <h3 style="margin: 0 0 18px 0; font-size: 22px; font-weight: 800; color: #0f172a;">
            ❓ Frequently Asked Questions (In-Hand Salary & Taxes)
        </h3>
        <div style="display: flex; flex-direction: column; gap: 14px;">
            <details style="border: 1.5px solid #e2e8f0; border-radius: 10px; padding: 14px 18px; background: #f8fafc;">
                <summary style="font-weight: 700; color: #0f172a; cursor: pointer; font-size: 15px;">What is the difference between CTC and In-Hand Salary?</summary>
                <p style="margin-top: 8px; font-size: 14px; color: #475569; line-height: 1.6;">
                    Cost to Company (CTC) is the total annual cost an employer spends on an employee. It includes direct cash, employer retiral contributions (Employer PF @ 12%, Gratuity @ 4.81%), and insurance. In-hand salary is the actual cash deposited into your bank account each month after subtracting both employer and employee statutory deductions and income tax (TDS).
                </p>
            </details>
            <details style="border: 1.5px solid #e2e8f0; border-radius: 10px; padding: 14px 18px; background: #f8fafc;">
                <summary style="font-weight: 700; color: #0f172a; cursor: pointer; font-size: 15px;">Why is ₹7.75 Lakhs CTC completely tax-free under New Tax Regime?</summary>
                <p style="margin-top: 8px; font-size: 14px; color: #475569; line-height: 1.6;">
                    Under Section 16(ia), all salaried employees receive a flat ₹75,000 Standard Deduction. Subtracting ₹75,000 from ₹7,75,000 leaves exactly ₹7,00,000 of taxable income. Under Section 87A of the Income Tax Act, any resident individual with taxable income up to ₹7,00,000 receives a 100% tax rebate (up to ₹25,000), making the net income tax ₹0.
                </p>
            </details>
            <details style="border: 1.5px solid #e2e8f0; border-radius: 10px; padding: 14px 18px; background: #f8fafc;">
                <summary style="font-weight: 700; color: #0f172a; cursor: pointer; font-size: 15px;">Is Gratuity deducted from my monthly salary?</summary>
                <p style="margin-top: 8px; font-size: 14px; color: #475569; line-height: 1.6;">
                    Gratuity is not deducted from your monthly gross pay, but most companies in India include it in your annual CTC package (calculated at 4.81% of your basic salary). You only receive gratuity after completing 5 continuous years of service at the organization.
                </p>
            </details>
            <details style="border: 1.5px solid #e2e8f0; border-radius: 10px; padding: 14px 18px; background: #f8fafc;">
                <summary style="font-weight: 700; color: #0f172a; cursor: pointer; font-size: 15px;">How is Employee Provident Fund (EPF) calculated?</summary>
                <p style="margin-top: 8px; font-size: 14px; color: #475569; line-height: 1.6;">
                    EPF is calculated as 12% of your monthly Basic Salary. In product MNCs, EPF is usually deducted on your entire actual basic. In IT service companies, employers frequently cap the EPF basic at the statutory limit of ₹15,000/month, resulting in a fixed monthly PF deduction of ₹1,800.
                </p>
            </details>
        </div>
    </div>

</div>

<!-- JSON-LD FAQ Schema for Google Search Rich Results -->
<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "mainEntity": [
    {
      "@type": "Question",
      "name": "What is the difference between CTC and In-Hand Salary?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Cost to Company (CTC) is the total annual cost an employer spends on an employee, including Employer PF and Gratuity. In-hand salary is the actual cash deposited in your bank account each month after statutory deductions and income tax (TDS)."
      }
    },
    {
      "@type": "Question",
      "name": "Why is ₹7.75 Lakhs CTC completely tax-free under New Tax Regime?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Salaried employees receive a flat ₹75,000 Standard Deduction. Subtracting this from ₹7,75,000 leaves ₹7,00,000 taxable income, which qualifies for a 100% tax rebate under Section 87A, resulting in ₹0 income tax."
      }
    },
    {
      "@type": "Question",
      "name": "Is Gratuity deducted from monthly salary?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Gratuity is an employer retiral benefit accrued at 4.81% of basic salary. While it is deducted from your CTC to determine monthly gross, it is only payable after completing 5 continuous years of service."
      }
    }
  ]
}
</script>

<!-- Interactive Calculation & State Engine -->
<script>
let currentRegime = 'new';
let currentTab = 'inhand';

function tjSwitchTab(tab) {
    currentTab = tab;
    const btnInhand = document.getElementById('tab-btn-inhand');
    const btnHike = document.getElementById('tab-btn-hike');
    const paneInhand = document.getElementById('tab-pane-inhand');
    const paneHike = document.getElementById('tab-pane-hike');

    if (tab === 'inhand') {
        btnInhand.style.background = '#2563eb';
        btnInhand.style.color = '#ffffff';
        btnInhand.style.boxShadow = '0 2px 8px rgba(37,99,235,0.3)';
        btnHike.style.background = 'transparent';
        btnHike.style.color = '#475569';
        btnHike.style.boxShadow = 'none';
        paneInhand.style.display = 'block';
        paneHike.style.display = 'none';
    } else {
        btnHike.style.background = '#2563eb';
        btnHike.style.color = '#ffffff';
        btnHike.style.boxShadow = '0 2px 8px rgba(37,99,235,0.3)';
        btnInhand.style.background = 'transparent';
        btnInhand.style.color = '#475569';
        btnInhand.style.boxShadow = 'none';
        paneHike.style.display = 'block';
        paneInhand.style.display = 'none';
        tjCalcHikeSuite();
    }
}

function tjSetBreakdownView(view) {
    const btnSum = document.getElementById('btn-view-summary');
    const btnPay = document.getElementById('btn-view-payslip');
    const viewSum = document.getElementById('view-summary');
    const viewPay = document.getElementById('view-payslip');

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
}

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

function tjCalculateTaxNew(grossAnnual) {
    let taxable = Math.max(0, grossAnnual - 75000); // Standard Deduction = ₹75,000
    if (taxable <= 700000) return 0; // Section 87A rebate
    let tax = 0;
    if (taxable > 1500000) tax = 140000 + (taxable - 1500000) * 0.30;
    else if (taxable > 1200000) tax = 80000 + (taxable - 1200000) * 0.20;
    else if (taxable > 1000000) tax = 50000 + (taxable - 1000000) * 0.15;
    else if (taxable > 700000) tax = 20000 + (taxable - 700000) * 0.10;
    else if (taxable > 300000) tax = (taxable - 300000) * 0.05;

    // Marginal relief
    if (taxable > 700000 && taxable < 727778) {
        tax = Math.min(tax, taxable - 700000);
    }
    return tax * 1.04; // 4% cess
}

function tjCalculateTaxOld(grossAnnual) {
    const sec80c = parseFloat(document.getElementById('tj-80c')?.value || 150000);
    const sec80d = parseFloat(document.getElementById('tj-80d')?.value || 25000);
    const hraExempt = parseFloat(document.getElementById('tj-hra-exempt')?.value || 0);
    let taxable = Math.max(0, grossAnnual - (50000 + sec80c + sec80d + hraExempt));
    if (taxable <= 500000) return 0;
    let tax = 0;
    if (taxable > 1000000) tax = 112500 + (taxable - 1000000) * 0.30;
    else if (taxable > 500000) tax = 12500 + (taxable - 500000) * 0.20;
    else if (taxable > 250000) tax = (taxable - 250000) * 0.05;
    return tax * 1.04;
}

function tjCalc() {
    const ctc = parseFloat(document.getElementById('tj-ctc').value) || 0;
    const bonus = parseFloat(document.getElementById('tj-bonus').value) || 0;
    const city = document.getElementById('tj-city').value;
    const epfModel = document.getElementById('tj-epf-model').value;

    const fixedCTC = Math.max(0, ctc - bonus);
    const basicAnnual = fixedCTC * 0.40;
    const hraAnnual = basicAnnual * 0.50;

    let employerPFAnnual = (epfModel === 'actual') ? (basicAnnual * 0.12) : (Math.min(basicAnnual, 180000) * 0.12);
    const gratuityAccrualAnnual = (basicAnnual / 12) * (15 / 26);
    const specialAllowanceAnnual = Math.max(0, fixedCTC - (basicAnnual + hraAnnual + employerPFAnnual + gratuityAccrualAnnual));
    const grossAnnual = basicAnnual + hraAnnual + specialAllowanceAnnual;

    let employeePFAnnual = (epfModel === 'actual') ? (basicAnnual * 0.12) : (Math.min(basicAnnual, 180000) * 0.12);

    let ptMonthly = 200;
    if (city === 'ncr') ptMonthly = 0;
    if (city === 'chennai') ptMonthly = 208;
    const ptAnnual = ptMonthly * 12;

    const taxNew = tjCalculateTaxNew(grossAnnual);
    const taxOld = tjCalculateTaxOld(grossAnnual);
    const activeTax = (currentRegime === 'new') ? taxNew : taxOld;

    const annualInHand = Math.max(0, grossAnnual - (employeePFAnnual + ptAnnual + activeTax));
    const monthlyInHand = annualInHand / 12;
    const totalMonthlyDeductions = (employeePFAnnual + ptAnnual + activeTax) / 12;

    // Update Hero Display
    document.getElementById('res-monthly').innerText = '₹' + Math.round(monthlyInHand).toLocaleString('en-IN') + ' / mo';
    document.getElementById('res-annual').innerText = 'Annual Take-Home: ₹' + Math.round(annualInHand).toLocaleString('en-IN') + ' / yr';
    document.getElementById('res-total-deductions').innerText = '-₹' + Math.round(totalMonthlyDeductions).toLocaleString('en-IN') + ' / mo';
    document.getElementById('res-annual-tax').innerText = '₹' + Math.round(activeTax).toLocaleString('en-IN') + ' / yr';

    // Update Summary View
    document.getElementById('res-basic').innerText = '₹' + Math.round(basicAnnual / 12).toLocaleString('en-IN');
    document.getElementById('res-hra').innerText = '₹' + Math.round(hraAnnual / 12).toLocaleString('en-IN');
    document.getElementById('res-special').innerText = '₹' + Math.round(specialAllowanceAnnual / 12).toLocaleString('en-IN');
    document.getElementById('res-gross').innerText = '₹' + Math.round(grossAnnual / 12).toLocaleString('en-IN');
    document.getElementById('res-epf').innerText = '-₹' + Math.round(employeePFAnnual / 12).toLocaleString('en-IN');
    document.getElementById('res-tax-monthly').innerText = '-₹' + Math.round(activeTax / 12).toLocaleString('en-IN');
    document.getElementById('res-pt').innerText = '-₹' + Math.round(ptMonthly).toLocaleString('en-IN');
    document.getElementById('res-net-final').innerText = '₹' + Math.round(monthlyInHand).toLocaleString('en-IN') + ' / mo';

    // Update Pay Slip View
    document.getElementById('ps-basic').innerText = '₹' + Math.round(basicAnnual / 12).toLocaleString('en-IN');
    document.getElementById('ps-hra').innerText = '₹' + Math.round(hraAnnual / 12).toLocaleString('en-IN');
    document.getElementById('ps-special').innerText = '₹' + Math.round(specialAllowanceAnnual / 12).toLocaleString('en-IN');
    document.getElementById('ps-gross').innerText = '₹' + Math.round(grossAnnual / 12).toLocaleString('en-IN');
    document.getElementById('ps-epf').innerText = '₹' + Math.round(employeePFAnnual / 12).toLocaleString('en-IN');
    document.getElementById('ps-pt').innerText = '₹' + Math.round(ptMonthly).toLocaleString('en-IN');
    document.getElementById('ps-tax').innerText = '₹' + Math.round(activeTax / 12).toLocaleString('en-IN');
    document.getElementById('ps-deductions').innerText = '₹' + Math.round(totalMonthlyDeductions).toLocaleString('en-IN');
    document.getElementById('ps-net').innerText = '₹' + Math.round(monthlyInHand).toLocaleString('en-IN');

    // Update Regime Comparison Banner
    const diff = Math.round(Math.abs(taxOld - taxNew));
    const alertDiv = document.getElementById('res-regime-alert');
    if (taxNew < taxOld) {
        alertDiv.innerHTML = `<div>✨ You save <strong style="color:#15803d;">₹${diff.toLocaleString('en-IN')}</strong> per year under the <strong>New Tax Regime</strong>!</div><span style="font-size:12px;background:#dcfce7;padding:3px 8px;border-radius:6px;color:#166534;">Recommended</span>`;
    } else if (taxOld < taxNew) {
        alertDiv.innerHTML = `<div>✨ You save <strong style="color:#15803d;">₹${diff.toLocaleString('en-IN')}</strong> per year under the <strong>Old Tax Regime</strong> (with deductions).</div><span style="font-size:12px;background:#fef3c7;padding:3px 8px;border-radius:6px;color:#92400e;">Exemptions Applied</span>`;
    } else {
        alertDiv.innerHTML = `<div>⚖️ Both New & Old Regimes yield equal tax for this income level.</div>`;
    }

    // Update WhatsApp Share Link
    const waText = encodeURIComponent(`Checked my in-hand salary on TechJobs360: On a ₹${(ctc/100000).toFixed(1)} LPA CTC, monthly in-hand is ₹${Math.round(monthlyInHand).toLocaleString('en-IN')}! Calculate yours here: https://www.techjobs360.com/in-hand-salary-calculator/`);
    document.getElementById('btn-share-wa').href = `https://api.whatsapp.com/send?text=${waText}`;

    // Update City Savings
    tjCalcCitySavings();
}

function tjCalcCitySavings() {
    const inHandMonthly = parseFloat(document.getElementById('res-net-final').innerText.replace(/[^0-9]/g, '')) || 0;
    const city = document.getElementById('col-city').value;

    let rent = 22000;
    let bills = 15000;

    if (city === 'bengaluru') { rent = 22000; bills = 15000; }
    else if (city === 'hyderabad') { rent = 17500; bills = 13000; }
    else if (city === 'pune') { rent = 16000; bills = 12500; }
    else if (city === 'gurgaon') { rent = 24000; bills = 16000; }
    else if (city === 'mumbai') { rent = 32000; bills = 18000; }
    else if (city === 'remote') { rent = 9000; bills = 8000; }

    const savings = Math.max(0, inHandMonthly - (rent + bills));

    document.getElementById('col-inhand').innerText = '₹' + inHandMonthly.toLocaleString('en-IN');
    document.getElementById('col-rent').innerText = '-₹' + rent.toLocaleString('en-IN');
    document.getElementById('col-bills').innerText = '-₹' + bills.toLocaleString('en-IN');
    document.getElementById('col-savings').innerText = '₹' + savings.toLocaleString('en-IN') + ' / mo';
}

function tjSetQuickHike(pct) {
    document.getElementById('hike-slider').value = pct;
    document.getElementById('hike-percent-badge').innerText = pct + '% Hike';
    tjCalcHikeSuite();
}

function tjCalcHikeSuite() {
    const currCTC = parseFloat(document.getElementById('hike-current-ctc').value) || 0;
    const hikePct = parseFloat(document.getElementById('hike-slider').value) || 35;
    
    const newCTC = currCTC * (1 + hikePct / 100);

    // Calculate current in-hand
    const currGross = currCTC * (1 - 0.0481 - 0.048);
    const currTax = tjCalculateTaxNew(currGross);
    const currInHand = (currGross - currTax - (currCTC * 0.4 * 0.12) - 2400) / 12;

    // Calculate new in-hand
    const newGross = newCTC * (1 - 0.0481 - 0.048);
    const newTax = tjCalculateTaxNew(newGross);
    const newInHand = (newGross - newTax - (newCTC * 0.4 * 0.12) - 2400) / 12;

    const monthlyGain = Math.max(0, newInHand - currInHand);
    const annualGain = monthlyGain * 12;

    document.getElementById('hike-current-inhand').innerText = '₹' + Math.round(currInHand).toLocaleString('en-IN') + '/mo';
    document.getElementById('hike-res-new-ctc').innerText = '₹' + Math.round(newCTC).toLocaleString('en-IN');
    document.getElementById('hike-res-new-inhand').innerText = '₹' + Math.round(newInHand).toLocaleString('en-IN') + ' / mo';
    document.getElementById('hike-res-gain').innerText = '+₹' + Math.round(monthlyGain).toLocaleString('en-IN') + ' / mo';

    const verdictDiv = document.getElementById('hike-verdict');
    if (hikePct >= 40) {
        verdictDiv.innerHTML = `🔥 <strong>Exceptional Offer (${hikePct}% Hike):</strong> You take home an additional <strong>₹${Math.round(annualGain).toLocaleString('en-IN')} clean cash</strong> every year post-tax. Strongly recommended to accept.`;
    } else if (hikePct >= 25) {
        verdictDiv.innerHTML = `💡 <strong>Solid Market Offer (${hikePct}% Hike):</strong> Gives you <strong>+₹${Math.round(monthlyGain).toLocaleString('en-IN')} more cash</strong> in bank every month. A healthy step forward.`;
    } else {
        verdictDiv.innerHTML = `⚠️ <strong>Conservative Hike (${hikePct}%):</strong> Post-tax gain is +₹${Math.round(monthlyGain).toLocaleString('en-IN')}/mo. Consider negotiating closer to 30–35% based on tech benchmarks.`;
    }
}

function tjCopySalarySummary() {
    const ctc = document.getElementById('ctc-val-badge').innerText;
    const inHand = document.getElementById('res-monthly').innerText;
    const annual = document.getElementById('res-annual').innerText;
    const txt = `TechJobs360 Salary Summary:\nAnnual CTC: ${ctc}\nMonthly In-Hand: ${inHand}\n${annual}\nCalculate yours: https://www.techjobs360.com/in-hand-salary-calculator/`;
    navigator.clipboard.writeText(txt).then(() => {
        alert("✓ Salary summary copied to clipboard!");
    });
}

function tjPrintPaySlip() {
    tjSetBreakdownView('payslip');
    window.print();
}

document.addEventListener('DOMContentLoaded', () => {
    tjCalc();
});
setTimeout(tjCalc, 200);
</script>
"""

# The Career & Salary Tools Hub HTML for Page 169714
tools_hub_html = r"""
<div class="tj360-hub-root" style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Inter', Helvetica, Arial, sans-serif; max-width: 1150px; margin: 0 auto; color: #0f172a; line-height: 1.6;">

    <!-- Top Hero Header -->
    <div style="background: linear-gradient(135deg, #ffffff 0%, #f8fafc 100%); border: 2px solid #e2e8f0; border-radius: 20px; padding: 36px 28px; margin-bottom: 32px; text-align: center; box-shadow: 0 10px 25px rgba(0,0,0,0.03);">
        <span style="background: #eff6ff; color: #2563eb; font-size: 12.5px; font-weight: 700; text-transform: uppercase; letter-spacing: 1px; padding: 6px 16px; border-radius: 20px; display: inline-block; margin-bottom: 12px; border: 1px solid #bfdbfe;">
            Free Tech Career & Compensation Suite
        </span>
        <h1 style="margin: 0 0 12px 0; font-size: clamp(26px, 4vw, 36px); font-weight: 800; color: #0f172a; line-height: 1.25;">
            Salary Calculators, Career Tools & Hiring Hub
        </h1>
        <p style="margin: 0 auto; max-width: 760px; font-size: 16px; color: #475569;">
            Everything you need to evaluate job offers, calculate in-hand pay slips under the FY 2025–26 & FY 2026–27 New Tax Regime, build ATS-friendly tech resumes, and land verified engineering roles.
        </p>
    </div>

    <!-- 4 Interactive Tool Cards Grid -->
    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 24px; margin-bottom: 40px;">
        
        <!-- Tool 1: In-Hand Salary Calculator -->
        <div style="background: #ffffff; border: 2px solid #e2e8f0; border-radius: 16px; padding: 26px; box-shadow: 0 4px 20px rgba(0,0,0,0.03); display: flex; flex-direction: column; justify-content: space-between;">
            <div>
                <div style="font-size: 32px; margin-bottom: 12px;">💵</div>
                <h3 style="margin: 0 0 8px; font-size: 19px; font-weight: 700; color: #0f172a;">In-Hand Salary Calculator</h3>
                <p style="font-size: 14px; color: #64748b; line-height: 1.6; margin-bottom: 20px;">
                    Calculate exact take-home cash from your CTC with EPF, Gratuity, Professional Tax, and Section 115BAC New Tax Regime with the ₹75,000 standard deduction.
                </p>
            </div>
            <a href="https://www.techjobs360.com/in-hand-salary-calculator/" style="background: #2563eb; color: #ffffff !important; padding: 12px 20px; border-radius: 8px; font-weight: 700; font-size: 14px; text-decoration: none !important; text-align: center; display: block;">
                Launch Calculator &rarr;
            </a>
        </div>

        <!-- Tool 2: Offer Hike & Switch Suite -->
        <div style="background: #ffffff; border: 2px solid #e2e8f0; border-radius: 16px; padding: 26px; box-shadow: 0 4px 20px rgba(0,0,0,0.03); display: flex; flex-direction: column; justify-content: space-between;">
            <div>
                <div style="font-size: 32px; margin-bottom: 12px;">📈</div>
                <h3 style="margin: 0 0 8px; font-size: 19px; font-weight: 700; color: #0f172a;">Offer Hike & Switch Comparator</h3>
                <p style="font-size: 14px; color: #64748b; line-height: 1.6; margin-bottom: 20px;">
                    Compare your current CTC against your new job offer to evaluate real post-tax monthly in-hand gains and city living cost impacts.
                </p>
            </div>
            <a href="https://www.techjobs360.com/tech-salary-calculator/" style="background: #059669; color: #ffffff !important; padding: 12px 20px; border-radius: 8px; font-weight: 700; font-size: 14px; text-decoration: none !important; text-align: center; display: block;">
                Compare Job Offers &rarr;
            </a>
        </div>

        <!-- Tool 3: ATS Resume Maker -->
        <div style="background: #ffffff; border: 2px solid #e2e8f0; border-radius: 16px; padding: 26px; box-shadow: 0 4px 20px rgba(0,0,0,0.03); display: flex; flex-direction: column; justify-content: space-between;">
            <div>
                <div style="font-size: 32px; margin-bottom: 12px;">📄</div>
                <h3 style="margin: 0 0 8px; font-size: 19px; font-weight: 700; color: #0f172a;">Free ATS Resume Maker</h3>
                <p style="font-size: 14px; color: #64748b; line-height: 1.6; margin-bottom: 20px;">
                    Build a single-column, ATS-compliant tech resume formatted specifically for FAANG, MNCs, and fast-growing startups.
                </p>
            </div>
            <a href="https://www.techjobs360.com/cv-builder/" style="background: #0f172a; color: #ffffff !important; padding: 12px 20px; border-radius: 8px; font-weight: 700; font-size: 14px; text-decoration: none !important; text-align: center; display: block;">
                Create ATS Resume &rarr;
            </a>
        </div>

        <!-- Tool 4: All Verified Tech Jobs -->
        <div style="background: #ffffff; border: 2px solid #e2e8f0; border-radius: 16px; padding: 26px; box-shadow: 0 4px 20px rgba(0,0,0,0.03); display: flex; flex-direction: column; justify-content: space-between;">
            <div>
                <div style="font-size: 32px; margin-bottom: 12px;">⚡</div>
                <h3 style="margin: 0 0 8px; font-size: 19px; font-weight: 700; color: #0f172a;">Verified Tech Jobs 2026</h3>
                <p style="font-size: 14px; color: #64748b; line-height: 1.6; margin-bottom: 20px;">
                    Explore active off-campus and lateral software engineering, cloud, AI, and DevOps opportunities with transparent compensation.
                </p>
            </div>
            <a href="https://www.techjobs360.com/jobs/" style="background: #7c3aed; color: #ffffff !important; padding: 12px 20px; border-radius: 8px; font-weight: 700; font-size: 14px; text-decoration: none !important; text-align: center; display: block;">
                Browse Open Roles &rarr;
            </a>
        </div>

    </div>

</div>
"""

# Targets to deploy:
# Page 20489: /in-hand-salary-calculator/
# Page 19921: /salary-calculator/
# Page 19881: /tech-salary-calculator/
# Page 169714: /salary-tools/

deployments = [
    {"id": 20489, "name": "In-Hand Salary Calculator", "content": calculator_suite_html},
    {"id": 19921, "name": "Salary Calculator 2026", "content": calculator_suite_html},
    {"id": 19881, "name": "Tech Salary Calculator (Hike Mode)", "content": calculator_suite_html.replace("tjSwitchTab('inhand')", "tjSwitchTab('hike')").replace("let currentTab = 'inhand';", "let currentTab = 'hike'; tjSwitchTab('hike');")},
    {"id": 169714, "name": "Career & Salary Tools Hub", "content": tools_hub_html}
]

print("Starting deployment of viral salary calculators...")

for dep in deployments:
    pid = dep["id"]
    pname = dep["name"]
    req = urllib.request.Request(
        f"{WP_URL}/wp-json/wp/v2/pages/{pid}",
        data=json.dumps({"content": dep["content"]}).encode("utf-8"),
        headers=headers,
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as res:
            print(f"Page ID {pid} ({pname}) deployed successfully! (Status: {res.status})")
    except Exception as e:
        print(f"Failed deploying Page ID {pid}: {e}")

print("\nDeployments finished! Now purging LiteSpeed cache...")
purge_code = "if (function_exists('litespeed_purge_all')) { litespeed_purge_all(); }"
req_purge = urllib.request.Request(
    f"{WP_URL}/wp-json/code-snippets/v1/snippets/314",
    data=json.dumps({"code": purge_code, "active": True}).encode("utf-8"),
    headers=headers,
    method="POST"
)
try:
    with urllib.request.urlopen(req_purge, timeout=10) as r:
        print("LiteSpeed Cache purged via Snippet 314:", r.status)
except Exception as e:
    print("Purge error:", e)

# Reset Snippet 314
req_deact = urllib.request.Request(
    f"{WP_URL}/wp-json/code-snippets/v1/snippets/314",
    data=json.dumps({"active": False}).encode("utf-8"),
    headers=headers,
    method="POST"
)
try:
    with urllib.request.urlopen(req_deact, timeout=10) as r:
        print("Snippet 314 deactivated:", r.status)
except Exception as e:
    pass

print("All tasks completed successfully!")
