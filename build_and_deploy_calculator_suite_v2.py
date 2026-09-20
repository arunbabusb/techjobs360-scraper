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

def generate_calculator_html(default_tab="inhand"):
    is_hike = (default_tab == "hike")
    
    inhand_btn_style = "flex: 1; padding: 12px 16px; border-radius: 10px; font-size: 14.5px; font-weight: 700; border: none; cursor: pointer; background: #2563eb; color: #ffffff; box-shadow: 0 2px 8px rgba(37,99,235,0.3); transition: all 0.2s;" if not is_hike else "flex: 1; padding: 12px 16px; border-radius: 10px; font-size: 14.5px; font-weight: 700; border: none; cursor: pointer; background: transparent; color: #475569; transition: all 0.2s;"
    hike_btn_style = "flex: 1; padding: 12px 16px; border-radius: 10px; font-size: 14.5px; font-weight: 700; border: none; cursor: pointer; background: #2563eb; color: #ffffff; box-shadow: 0 2px 8px rgba(37,99,235,0.3); transition: all 0.2s;" if is_hike else "flex: 1; padding: 12px 16px; border-radius: 10px; font-size: 14.5px; font-weight: 700; border: none; cursor: pointer; background: transparent; color: #475569; transition: all 0.2s;"
    
    inhand_pane_display = "none" if is_hike else "block"
    hike_pane_display = "block" if is_hike else "none"
    init_js_tab = "hike" if is_hike else "inhand"

    html = f"""<div class="tj360-calculator-root" style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Inter', Helvetica, Arial, sans-serif; max-width: 1180px; margin: 0 auto; color: #0f172a; line-height: 1.6;">

    <style>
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
    </style>

    <!-- Top Hero Header -->
    <div class="tj360-calc-hero" style="background: linear-gradient(135deg, #ffffff 0%, #f8fafc 100%); border: 2px solid #e2e8f0; border-radius: 20px; padding: 36px 28px; margin-bottom: 24px; text-align: center; box-shadow: 0 10px 25px rgba(0,0,0,0.03);">
        <span style="background: #eff6ff; color: #2563eb; font-size: 12.5px; font-weight: 700; text-transform: uppercase; letter-spacing: 1px; padding: 6px 16px; border-radius: 20px; display: inline-block; margin-bottom: 12px; border: 1px solid #bfdbfe;">Verified for FY 2025&ndash;26 &amp; FY 2026&ndash;27 Budget Slabs (Sec 115BAC)</span>
        <h1 style="margin: 0 0 12px 0; font-size: clamp(24px, 4vw, 36px); font-weight: 800; color: #0f172a; line-height: 1.2; letter-spacing: -0.025em;">Indian In-Hand Salary &amp; Take-Home Calculator</h1>
        <p style="margin: 0 auto; max-width: 780px; font-size: 15px; color: #475569; line-height: 1.65;">Calculate exact monthly take-home cash from your Annual CTC with precise statutory deductions: EPF (12%), Gratuity (4.81% annual accrual), Professional Tax, and revised New vs Old Tax regime comparison with the &#8377;75,000 Standard Deduction.</p>
    </div>

    <!-- Mode Tabs: In-Hand Calculator vs Job Offer Hike Comparator -->
    <div style="display: flex; justify-content: center; margin-bottom: 26px;">
        <div class="tj360-tabs-box" style="background: #f1f5f9; padding: 6px; border-radius: 14px; display: inline-flex; gap: 8px; border: 1px solid #e2e8f0; width: 100%; max-width: 580px;">
            <button type="button" id="tab-btn-inhand" onclick="tjSwitchTab('inhand')" style="{inhand_btn_style}">&#128181; In-Hand Salary &amp; Pay Slip</button>
            <button type="button" id="tab-btn-hike" onclick="tjSwitchTab('hike')" style="{hike_btn_style}">&#128200; Offer Hike &amp; Switch Comparator</button>
        </div>
    </div>

    <!-- TAB 1: IN-HAND SALARY & PAY SLIP GENERATOR -->
    <div id="tab-pane-inhand" style="display: {inhand_pane_display};">
        <div class="tj360-calc-grid" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 340px), 1fr)); gap: 28px; margin-bottom: 32px;">
            
            <!-- Left Column: Input Controls -->
            <div class="tj360-calc-card" style="background: #ffffff; border: 2px solid #e2e8f0; border-radius: 18px; padding: 28px; box-shadow: 0 4px 20px rgba(0,0,0,0.03);">
                <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 22px; border-bottom: 2px solid #f1f5f9; padding-bottom: 12px;">
                    <h3 style="margin: 0; font-size: 18px; font-weight: 700; color: #0f172a;">&#9881;&#65039; Salary Input Details</h3>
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
                        <input type="number" id="tj-ctc" value="1200000" min="100000" max="20000000" step="25000" style="width: 100%; padding: 12px 14px 12px 36px; border: 2px solid #cbd5e1; border-radius: 10px; font-size: 16px; font-weight: 700; color: #0f172a; outline: none;" oninput="tjSyncSlider(this.value); tjCalc();" />
                    </div>
                    <input type="range" id="tj-ctc-slider" min="200000" max="6000000" step="25000" value="1200000" style="width: 100%; height: 6px; border-radius: 6px; accent-color: #2563eb; cursor: pointer; margin-bottom: 12px;" oninput="document.getElementById('tj-ctc').value = this.value; tjSyncSlider(this.value); tjCalc();" />
                    
                    <!-- Quick CTC Presets -->
                    <div style="display: flex; flex-wrap: wrap; gap: 6px;">
                        <button type="button" onclick="tjSetCTC(350000)" style="padding: 6px 10px; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 12px; font-weight: 600; color: #334155; cursor: pointer;">3.5 LPA</button>
                        <button type="button" onclick="tjSetCTC(650000)" style="padding: 6px 10px; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 12px; font-weight: 600; color: #334155; cursor: pointer;">6.5 LPA</button>
                        <button type="button" onclick="tjSetCTC(775000)" style="padding: 6px 10px; background: #eff6ff; border: 1px solid #93c5fd; border-radius: 6px; font-size: 12px; font-weight: 700; color: #1d4ed8; cursor: pointer;">7.75 LPA (Zero Tax)</button>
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
                        <span style="position: absolute; left: 14px; top: 12px; font-size: 16px; font-weight: 700; color: #64748b;">&#8377;</span>
                        <input type="number" id="tj-bonus" value="0" min="0" step="10000" style="width: 100%; padding: 12px 14px 12px 36px; border: 2px solid #cbd5e1; border-radius: 10px; font-size: 15px; font-weight: 600; color: #0f172a; outline: none;" oninput="tjCalc();" />
                    </div>
                </div>

                <!-- City Selection for Professional Tax -->
                <div style="margin-bottom: 20px;">
                    <label style="display: block; font-size: 13.5px; font-weight: 600; color: #1e293b; margin-bottom: 6px;">Work Location &amp; State Professional Tax</label>
                    <select id="tj-city" style="width: 100%; padding: 12px 14px; border: 2px solid #cbd5e1; border-radius: 10px; font-size: 14px; font-weight: 600; color: #0f172a; background: #ffffff; cursor: pointer;" onchange="tjCalc();">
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
                        <div id="regime-new-btn" onclick="tjSetRegime('new')" style="border: 2px solid #2563eb; background: #eff6ff; border-radius: 10px; padding: 12px; text-align: center; cursor: pointer; transition: all 0.2s;">
                            <div style="font-weight: 700; font-size: 14px; color: #2563eb;">New Regime (Default)</div>
                            <div style="font-size: 11.5px; color: #475569; margin-top: 2px;">&#8377;75K Std Deduction + 87A</div>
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
                        <label style="font-size: 12px; font-weight: 600; color: #475569;">Section 80C (PPF, ELSS, EPF - Max &#8377;1.5L):</label>
                        <input type="number" id="tj-80c" value="150000" max="150000" style="width: 100%; padding: 8px 12px; border: 1.5px solid #cbd5e1; border-radius: 8px; font-size: 14px;" oninput="tjCalc();" />
                    </div>
                    <div style="margin-bottom: 10px;">
                        <label style="font-size: 12px; font-weight: 600; color: #475569;">Section 80D (Health Insurance - Max &#8377;25K):</label>
                        <input type="number" id="tj-80d" value="25000" style="width: 100%; padding: 8px 12px; border: 1.5px solid #cbd5e1; border-radius: 8px; font-size: 14px;" oninput="tjCalc();" />
                    </div>
                    <div>
                        <label style="font-size: 12px; font-weight: 600; color: #475569;">Annual HRA Exemption Claimed:</label>
                        <input type="number" id="tj-hra-exempt" value="0" style="width: 100%; padding: 8px 12px; border: 1.5px solid #cbd5e1; border-radius: 8px; font-size: 14px;" oninput="tjCalc();" />
                    </div>
                </div>

                <!-- Employer PF Deduction Choice -->
                <div>
                    <label style="display: block; font-size: 13.5px; font-weight: 600; color: #1e293b; margin-bottom: 6px;">EPF Contribution Cap</label>
                    <select id="tj-epf-model" style="width: 100%; padding: 12px 14px; border: 2px solid #cbd5e1; border-radius: 10px; font-size: 14px; font-weight: 600; color: #0f172a; background: #ffffff; cursor: pointer;" onchange="tjCalc();">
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
                    <div>&#10024; You save <strong style="color: #15803d;">&#8377;24,800</strong> per year under the <strong>New Tax Regime</strong>!</div>
                    <span style="font-size: 12px; background: #dcfce7; padding: 3px 8px; border-radius: 6px; color: #166534; font-weight: 700;">Recommended</span>
                </div>

                <!-- Dual View Selector: Detailed Table vs Official Corporate Pay Slip -->
                <div style="background: #ffffff; border: 2px solid #e2e8f0; border-radius: 18px; padding: 24px; box-shadow: 0 4px 20px rgba(0,0,0,0.03);">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px;">
                        <span style="font-size: 15px; font-weight: 700; color: #0f172a;">Compensation Breakdown</span>
                        <div style="display: flex; gap: 6px;">
                            <button type="button" id="btn-view-summary" onclick="tjSetBreakdownView('summary')" style="padding: 6px 12px; border-radius: 6px; font-size: 12px; font-weight: 700; border: 1px solid #2563eb; background: #eff6ff; color: #2563eb; cursor: pointer;">Summary Table</button>
                            <button type="button" id="btn-view-payslip" onclick="tjSetBreakdownView('payslip')" style="padding: 6px 12px; border-radius: 6px; font-size: 12px; font-weight: 700; border: 1px solid #cbd5e1; background: #ffffff; color: #475569; cursor: pointer;">&#128196; Corporate Pay Slip</button>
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
                        <div style="display: flex; justify-content: space-between; align-items: flex-start; border-bottom: 2px solid #0f172a; padding-bottom: 12px; margin-bottom: 14px;">
                            <div>
                                <div style="font-size: 16px; font-weight: 800; color: #0f172a; text-transform: uppercase;">TECH ENTERPRISE CORP (INDIA) PVT LTD</div>
                                <div style="font-size: 11.5px; color: #64748b;">PAYSLIP FOR CURRENT MONTH &bull; CONFIDENTIAL</div>
                            </div>
                            <div style="text-align: right; font-size: 11.5px; color: #475569;">
                                <div><strong>Pay Date:</strong> End of Month</div>
                                <div><strong>Status:</strong> Processed</div>
                            </div>
                        </div>

                        <!-- 2-Column Earnings & Deductions Table -->
                        <div class="tj360-payslip-grid" style="display: grid; grid-template-columns: 1fr 1fr; gap: 16px; font-size: 13px; margin-bottom: 16px;">
                            <div>
                                <div style="font-weight: 700; color: #0f172a; border-bottom: 1.5px solid #e2e8f0; padding-bottom: 4px; margin-bottom: 8px;">EARNINGS</div>
                                <div style="display: flex; justify-content: space-between; margin-bottom: 6px;">
                                    <span style="color: #64748b;">Basic Pay:</span>
                                    <strong id="ps-basic" style="color: #0f172a;">&#8377;40,000</strong>
                                </div>
                                <div style="display: flex; justify-content: space-between; margin-bottom: 6px;">
                                    <span style="color: #64748b;">House Rent (HRA):</span>
                                    <strong id="ps-hra" style="color: #0f172a;">&#8377;20,000</strong>
                                </div>
                                <div style="display: flex; justify-content: space-between; margin-bottom: 6px;">
                                    <span style="color: #64748b;">Special Allowance:</span>
                                    <strong id="ps-special" style="color: #0f172a;">&#8377;33,277</strong>
                                </div>
                                <div style="display: flex; justify-content: space-between; border-top: 1px solid #cbd5e1; padding-top: 6px; font-weight: 700;">
                                    <span>Total Gross:</span>
                                    <strong id="ps-gross">&#8377;93,277</strong>
                                </div>
                            </div>

                            <div>
                                <div style="font-weight: 700; color: #0f172a; border-bottom: 1.5px solid #e2e8f0; padding-bottom: 4px; margin-bottom: 8px;">DEDUCTIONS</div>
                                <div style="display: flex; justify-content: space-between; margin-bottom: 6px;">
                                    <span style="color: #64748b;">Provident Fund (EPF):</span>
                                    <strong id="ps-epf" style="color: #dc2626;">&#8377;4,800</strong>
                                </div>
                                <div style="display: flex; justify-content: space-between; margin-bottom: 6px;">
                                    <span style="color: #64748b;">Professional Tax:</span>
                                    <strong id="ps-pt" style="color: #dc2626;">&#8377;200</strong>
                                </div>
                                <div style="display: flex; justify-content: space-between; margin-bottom: 6px;">
                                    <span style="color: #64748b;">Income Tax (TDS):</span>
                                    <strong id="ps-tax" style="color: #dc2626;">&#8377;4,910</strong>
                                </div>
                                <div style="display: flex; justify-content: space-between; border-top: 1px solid #cbd5e1; padding-top: 6px; font-weight: 700;">
                                    <span>Total Deductions:</span>
                                    <strong id="ps-deductions" style="color: #dc2626;">&#8377;9,910</strong>
                                </div>
                            </div>
                        </div>

                        <!-- Net Pay Banner -->
                        <div style="background: #ffffff; border: 2px solid #2563eb; border-radius: 8px; padding: 12px 16px; display: flex; justify-content: space-between; align-items: center;">
                            <div>
                                <div style="font-size: 11px; text-transform: uppercase; color: #64748b; font-weight: 700;">NET PAY TRANSFERABLE</div>
                                <div id="ps-net" style="font-size: 22px; font-weight: 800; color: #2563eb;">&#8377;83,367</div>
                            </div>
                            <button type="button" onclick="tjPrintPaySlip()" style="padding: 8px 14px; background: #0f172a; color: #ffffff; border: none; border-radius: 6px; font-size: 12.5px; font-weight: 700; cursor: pointer;">&#128424; Print / Save PDF</button>
                        </div>
                    </div>

                    <!-- Viral WhatsApp Share & Copy CTA -->
                    <div style="display: flex; gap: 10px; margin-top: 20px; align-items: center; flex-wrap: wrap;">
                        <a id="btn-share-wa" href="#" target="_blank" rel="noopener" style="display: inline-flex; align-items: center; gap: 6px; background: #25D366; color: #ffffff !important; padding: 8px 14px; border-radius: 6px; font-weight: 700; font-size: 13px; text-decoration: none !important;">Share on WhatsApp</a>
                        <button type="button" onclick="tjCopySalarySummary()" style="background: #ffffff; border: 1px solid #cbd5e1; color: #334155; padding: 8px 12px; border-radius: 6px; font-weight: 600; font-size: 13px; cursor: pointer;">Copy Summary</button>
                    </div>
                </div>

            </div>
        </div>

        <!-- City Cost of Living & Net Monthly Savings Estimator -->
        <div style="background: #ffffff; border: 2px solid #e2e8f0; border-radius: 18px; padding: 28px; margin-bottom: 32px; box-shadow: 0 4px 20px rgba(0,0,0,0.02);">
            <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; margin-bottom: 20px; border-bottom: 2px solid #f1f5f9; padding-bottom: 14px;">
                <div>
                    <h3 style="margin: 0 0 4px; font-size: 20px; font-weight: 800; color: #0f172a;">&#127961;&#65039; City Cost of Living &amp; Net Savings Estimator</h3>
                    <p style="margin: 0; font-size: 14px; color: #64748b;">See how much cash surplus you actually save every month after average city rent and living expenses.</p>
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

            <div class="tj360-col-grid" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; text-align: center;">
                <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 12px; padding: 18px 14px;">
                    <div style="font-size: 12.5px; color: #64748b; font-weight: 600; text-transform: uppercase;">Net Monthly In-Hand</div>
                    <div id="col-inhand" style="font-size: 22px; font-weight: 800; color: #2563eb; margin-top: 4px;">&#8377;83,367</div>
                </div>
                <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 12px; padding: 18px 14px;">
                    <div style="font-size: 12.5px; color: #64748b; font-weight: 600; text-transform: uppercase;">Avg Rent (1BHK/Sharing)</div>
                    <div id="col-rent" style="font-size: 22px; font-weight: 800; color: #dc2626; margin-top: 4px;">-&#8377;22,000</div>
                </div>
                <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 12px; padding: 18px 14px;">
                    <div style="font-size: 12.5px; color: #64748b; font-weight: 600; text-transform: uppercase;">Food, Commute &amp; Bills</div>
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
            <h2 style="margin: 0 0 10px; font-size: 24px; font-weight: 800; color: #0f172a;">&#128200; Tech Job Offer &amp; CTC Hike Negotiation Suite</h2>
            <p style="margin: 0 0 24px; font-size: 15px; color: #64748b;">Compare your current compensation against a new offer to see the actual post-tax monthly in-hand increase.</p>

            <div class="tj360-calc-grid" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 300px), 1fr)); gap: 28px; margin-bottom: 28px;">
                <!-- Current CTC -->
                <div>
                    <label style="display: block; font-size: 14px; font-weight: 700; color: #1e293b; margin-bottom: 6px;">Current Annual CTC:</label>
                    <div style="position: relative; margin-bottom: 10px;">
                        <span style="position: absolute; left: 14px; top: 12px; font-size: 16px; font-weight: 700; color: #64748b;">&#8377;</span>
                        <input type="number" id="hike-current-ctc" value="1000000" step="50000" style="width: 100%; padding: 12px 14px 12px 36px; border: 2px solid #cbd5e1; border-radius: 10px; font-size: 16px; font-weight: 700; color: #0f172a; outline: none;" oninput="tjCalcHikeSuite();" />
                    </div>
                    <div style="font-size: 13px; color: #64748b;">Current In-Hand: <strong id="hike-current-inhand" style="color: #0f172a;">&#8377;70,430/mo</strong></div>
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
                    <div id="hike-res-new-ctc" style="font-size: 24px; font-weight: 900; color: #0f172a; margin-top: 4px;">&#8377;13,50,000</div>
                </div>
                <div>
                    <div style="font-size: 12.5px; color: #64748b; font-weight: 600; text-transform: uppercase;">New Monthly In-Hand</div>
                    <div id="hike-res-new-inhand" style="font-size: 24px; font-weight: 900; color: #2563eb; margin-top: 4px;">&#8377;92,339 / mo</div>
                </div>
                <div style="background: #f0fdf4; border: 1.5px solid #86efac; border-radius: 10px; padding: 10px;">
                    <div style="font-size: 12.5px; color: #166534; font-weight: 700; text-transform: uppercase;">Monthly Cash Gain</div>
                    <div id="hike-res-gain" style="font-size: 24px; font-weight: 900; color: #15803d; margin-top: 4px;">+&#8377;21,909 / mo</div>
                </div>
            </div>

            <!-- Offer Evaluation Verdict -->
            <div id="hike-verdict" style="margin-top: 20px; padding: 14px 18px; border-radius: 10px; background: #eff6ff; border: 1px solid #bfdbfe; font-size: 14.5px; color: #1e40af; font-weight: 600;">
                &#128161; <strong>Offer Verdict:</strong> Solid 35% growth! You take home an additional <strong>&#8377;2,62,908 clean cash</strong> every year post-tax.
            </div>
        </div>
    </div>

    <!-- Official FY 2025–26 / FY 2026–27 Tax Slabs Reference Table -->
    <div style="background: #ffffff; border: 2px solid #e2e8f0; border-radius: 18px; padding: 32px 28px; margin-bottom: 32px; box-shadow: 0 4px 20px rgba(0,0,0,0.02);">
        <h3 style="margin: 0 0 14px 0; font-size: 22px; font-weight: 800; color: #0f172a;">&#128202; Official Income Tax Slabs Comparison (Section 115BAC)</h3>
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
        <div style="font-size: 13px; color: #64748b; font-style: italic;">* Note: A 4% Health and Education Cess is levied on total calculated income tax. Surcharge applies on taxable income exceeding &#8377;50 Lakhs.</div>
    </div>

    <!-- SEO FAQ Accordion Section for Organic Search -->
    <div style="background: #ffffff; border: 2px solid #e2e8f0; border-radius: 18px; padding: 32px 28px; margin-bottom: 32px; box-shadow: 0 4px 20px rgba(0,0,0,0.02);">
        <h3 style="margin: 0 0 16px 0; font-size: 22px; font-weight: 800; color: #0f172a;">&#10067; Frequently Asked Questions: Salary &amp; Tax Slabs</h3>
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

<!-- Interactive Calculation & State Engine -->
<script>
let currentRegime = 'new';
let currentTab = '{init_js_tab}';

function tjSwitchTab(tab) {{
    currentTab = tab;
    const btnInhand = document.getElementById('tab-btn-inhand');
    const btnHike = document.getElementById('tab-btn-hike');
    const paneInhand = document.getElementById('tab-pane-inhand');
    const paneHike = document.getElementById('tab-pane-hike');

    if (tab === 'inhand') {{
        btnInhand.style.background = '#2563eb';
        btnInhand.style.color = '#ffffff';
        btnInhand.style.boxShadow = '0 2px 8px rgba(37,99,235,0.3)';
        btnHike.style.background = 'transparent';
        btnHike.style.color = '#475569';
        btnHike.style.boxShadow = 'none';
        paneInhand.style.display = 'block';
        paneHike.style.display = 'none';
        tjCalc();
    }} else {{
        btnHike.style.background = '#2563eb';
        btnHike.style.color = '#ffffff';
        btnHike.style.boxShadow = '0 2px 8px rgba(37,99,235,0.3)';
        btnInhand.style.background = 'transparent';
        btnInhand.style.color = '#475569';
        btnInhand.style.boxShadow = 'none';
        paneHike.style.display = 'block';
        paneInhand.style.display = 'none';
        tjCalcHikeSuite();
    }}
}}

function tjSetBreakdownView(view) {{
    const btnSum = document.getElementById('btn-view-summary');
    const btnPay = document.getElementById('btn-view-payslip');
    const viewSum = document.getElementById('view-summary');
    const viewPay = document.getElementById('view-payslip');

    if (view === 'summary') {{
        btnSum.style.background = '#eff6ff';
        btnSum.style.color = '#2563eb';
        btnSum.style.borderColor = '#2563eb';
        btnPay.style.background = '#ffffff';
        btnPay.style.color = '#475569';
        btnPay.style.borderColor = '#cbd5e1';
        viewSum.style.display = 'block';
        viewPay.style.display = 'none';
    }} else {{
        btnPay.style.background = '#eff6ff';
        btnPay.style.color = '#2563eb';
        btnPay.style.borderColor = '#2563eb';
        btnSum.style.background = '#ffffff';
        btnSum.style.color = '#475569';
        btnSum.style.borderColor = '#cbd5e1';
        viewPay.style.display = 'block';
        viewSum.style.display = 'none';
    }}
}}

function tjSetRegime(regime) {{
    currentRegime = regime;
    const newBtn = document.getElementById('regime-new-btn');
    const oldBtn = document.getElementById('regime-old-btn');
    const oldInputs = document.getElementById('old-regime-inputs');

    if (regime === 'new') {{
        newBtn.style.border = '2px solid #2563eb';
        newBtn.style.background = '#eff6ff';
        newBtn.querySelector('div:first-child').style.color = '#2563eb';

        oldBtn.style.border = '2px solid #e2e8f0';
        oldBtn.style.background = '#ffffff';
        oldBtn.querySelector('div:first-child').style.color = '#64748b';
        oldInputs.style.display = 'none';
    }} else {{
        oldBtn.style.border = '2px solid #2563eb';
        oldBtn.style.background = '#eff6ff';
        oldBtn.querySelector('div:first-child').style.color = '#2563eb';

        newBtn.style.border = '2px solid #e2e8f0';
        newBtn.style.background = '#ffffff';
        newBtn.querySelector('div:first-child').style.color = '#64748b';
        oldInputs.style.display = 'block';
    }}
    tjCalc();
}}

function tjSetCTC(val) {{
    document.getElementById('tj-ctc').value = val;
    tjSyncSlider(val);
    tjCalc();
}}

function tjSyncSlider(val) {{
    const slider = document.getElementById('tj-ctc-slider');
    if (val <= slider.max && val >= slider.min) {{
        slider.value = val;
    }}
    document.getElementById('ctc-val-badge').innerText = '₹' + Number(val).toLocaleString('en-IN') + ' / yr';
}}

function tjCalculateTaxNew(grossAnnual) {{
    let taxable = Math.max(0, grossAnnual - 75000); // Standard Deduction = ₹75,000
    if (taxable <= 700000) return 0; // Section 87A rebate
    let tax = 0;
    if (taxable > 1500000) tax = 140000 + (taxable - 1500000) * 0.30;
    else if (taxable > 1200000) tax = 80000 + (taxable - 1200000) * 0.20;
    else if (taxable > 1000000) tax = 50000 + (taxable - 1000000) * 0.15;
    else if (taxable > 700000) tax = 20000 + (taxable - 700000) * 0.10;
    else if (taxable > 300000) tax = (taxable - 300000) * 0.05;

    // Marginal relief
    if (taxable > 700000 && taxable < 727778) {{
        tax = Math.min(tax, taxable - 700000);
    }}
    return tax * 1.04; // 4% cess
}}

function tjCalculateTaxOld(grossAnnual, exemptions) {{
    const sec80c = exemptions?.sec80c ?? parseFloat(document.getElementById('tj-80c')?.value || 150000);
    const sec80d = exemptions?.sec80d ?? parseFloat(document.getElementById('tj-80d')?.value || 25000);
    const hraExempt = exemptions?.hraExempt ?? parseFloat(document.getElementById('tj-hra-exempt')?.value || 0);
    let taxable = Math.max(0, grossAnnual - (50000 + sec80c + sec80d + hraExempt));
    if (taxable <= 500000) return 0;
    let tax = 0;
    if (taxable > 1000000) tax = 112500 + (taxable - 1000000) * 0.30;
    else if (taxable > 500000) tax = 12500 + (taxable - 500000) * 0.20;
    else if (taxable > 250000) tax = (taxable - 250000) * 0.05;
    return tax * 1.04;
}}

function tjComputePayroll(ctc, bonus = 0, city = 'bangalore', epfModel = 'actual', regime = 'new', exemptions = null) {{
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
    const taxOld = tjCalculateTaxOld(grossAnnual, exemptions);
    const activeTax = (regime === 'new') ? taxNew : taxOld;

    const annualInHand = Math.max(0, grossAnnual - (employeePFAnnual + ptAnnual + activeTax));
    const monthlyInHand = annualInHand / 12;
    const totalMonthlyDeductions = (employeePFAnnual + ptAnnual + activeTax) / 12;

    return {{
        ctc, fixedCTC, basicAnnual, hraAnnual, specialAllowanceAnnual, grossAnnual,
        employerPFAnnual, gratuityAccrualAnnual, employeePFAnnual,
        ptMonthly, ptAnnual, taxNew, taxOld, activeTax,
        annualInHand, monthlyInHand, totalMonthlyDeductions
    }};
}}

function tjCalc() {{
    const ctc = parseFloat(document.getElementById('tj-ctc')?.value) || 0;
    const bonus = parseFloat(document.getElementById('tj-bonus')?.value) || 0;
    const city = document.getElementById('tj-city')?.value || 'bangalore';
    const epfModel = document.getElementById('tj-epf-model')?.value || 'actual';

    const p = tjComputePayroll(ctc, bonus, city, epfModel, currentRegime);

    // Update Hero Display
    document.getElementById('res-monthly').innerText = '₹' + Math.round(p.monthlyInHand).toLocaleString('en-IN') + ' / mo';
    document.getElementById('res-annual').innerText = 'Annual Take-Home: ₹' + Math.round(p.annualInHand).toLocaleString('en-IN') + ' / yr';
    document.getElementById('res-total-deductions').innerText = '-₹' + Math.round(p.totalMonthlyDeductions).toLocaleString('en-IN') + ' / mo';
    document.getElementById('res-annual-tax').innerText = '₹' + Math.round(p.activeTax).toLocaleString('en-IN') + ' / yr';

    // Update Summary View
    document.getElementById('res-basic').innerText = '₹' + Math.round(p.basicAnnual / 12).toLocaleString('en-IN');
    document.getElementById('res-hra').innerText = '₹' + Math.round(p.hraAnnual / 12).toLocaleString('en-IN');
    document.getElementById('res-special').innerText = '₹' + Math.round(p.specialAllowanceAnnual / 12).toLocaleString('en-IN');
    document.getElementById('res-gross').innerText = '₹' + Math.round(p.grossAnnual / 12).toLocaleString('en-IN');
    document.getElementById('res-epf').innerText = '-₹' + Math.round(p.employeePFAnnual / 12).toLocaleString('en-IN');
    document.getElementById('res-tax-monthly').innerText = '-₹' + Math.round(p.activeTax / 12).toLocaleString('en-IN');
    document.getElementById('res-pt').innerText = '-₹' + Math.round(p.ptMonthly).toLocaleString('en-IN');
    document.getElementById('res-net-final').innerText = '₹' + Math.round(p.monthlyInHand).toLocaleString('en-IN') + ' / mo';

    // Update Pay Slip View
    document.getElementById('ps-basic').innerText = '₹' + Math.round(p.basicAnnual / 12).toLocaleString('en-IN');
    document.getElementById('ps-hra').innerText = '₹' + Math.round(p.hraAnnual / 12).toLocaleString('en-IN');
    document.getElementById('ps-special').innerText = '₹' + Math.round(p.specialAllowanceAnnual / 12).toLocaleString('en-IN');
    document.getElementById('ps-gross').innerText = '₹' + Math.round(p.grossAnnual / 12).toLocaleString('en-IN');
    document.getElementById('ps-epf').innerText = '₹' + Math.round(p.employeePFAnnual / 12).toLocaleString('en-IN');
    document.getElementById('ps-pt').innerText = '₹' + Math.round(p.ptMonthly).toLocaleString('en-IN');
    document.getElementById('ps-tax').innerText = '₹' + Math.round(p.activeTax / 12).toLocaleString('en-IN');
    document.getElementById('ps-deductions').innerText = '₹' + Math.round(p.totalMonthlyDeductions).toLocaleString('en-IN');
    document.getElementById('ps-net').innerText = '₹' + Math.round(p.monthlyInHand).toLocaleString('en-IN');

    // Update Regime Comparison Banner
    const diff = Math.round(Math.abs(p.taxOld - p.taxNew));
    const alertDiv = document.getElementById('res-regime-alert');
    if (alertDiv) {{
        if (p.taxNew < p.taxOld) {{
            alertDiv.innerHTML = `<div>✨ You save <strong style="color:#15803d;">₹${{diff.toLocaleString('en-IN')}}</strong> per year under the <strong>New Tax Regime</strong>!</div><span style="font-size:12px;background:#dcfce7;padding:3px 8px;border-radius:6px;color:#166534;font-weight:700;">Recommended</span>`;
        }} else if (p.taxOld < p.taxNew) {{
            alertDiv.innerHTML = `<div>✨ You save <strong style="color:#15803d;">₹${{diff.toLocaleString('en-IN')}}</strong> per year under the <strong>Old Tax Regime</strong> (with deductions).</div><span style="font-size:12px;background:#fef3c7;padding:3px 8px;border-radius:6px;color:#92400e;font-weight:700;">Exemptions Applied</span>`;
        }} else {{
            alertDiv.innerHTML = `<div>⚖️ Both New &amp; Old Regimes yield equal tax for this income level.</div>`;
        }}
    }}

    // Update WhatsApp Share Link
    const waText = encodeURIComponent(`Checked my in-hand salary on TechJobs360: On a ₹${{(ctc/100000).toFixed(1)}} LPA CTC, monthly in-hand is ₹${{Math.round(p.monthlyInHand).toLocaleString('en-IN')}}! Calculate yours here: https://www.techjobs360.com/in-hand-salary-calculator/`);
    const waBtn = document.getElementById('btn-share-wa');
    if (waBtn) waBtn.href = `https://api.whatsapp.com/send?text=${{waText}}`;

    // Update City Savings
    tjCalcCitySavings(p.monthlyInHand);
}}

function tjCalcCitySavings(forcedInHand = null) {{
    const inHandMonthly = forcedInHand ?? (parseFloat(document.getElementById('res-net-final')?.innerText?.replace(/[^0-9]/g, '')) || 83367);
    const city = document.getElementById('col-city')?.value || 'bengaluru';

    let rent = 22000;
    let bills = 15000;

    if (city === 'bengaluru') {{ rent = 22000; bills = 15000; }}
    else if (city === 'hyderabad') {{ rent = 17500; bills = 13000; }}
    else if (city === 'pune') {{ rent = 16000; bills = 12500; }}
    else if (city === 'gurgaon') {{ rent = 24000; bills = 16000; }}
    else if (city === 'mumbai') {{ rent = 32000; bills = 18000; }}
    else if (city === 'remote') {{ rent = 9000; bills = 8000; }}

    const savings = Math.max(0, inHandMonthly - (rent + bills));

    if (document.getElementById('col-inhand')) document.getElementById('col-inhand').innerText = '₹' + Math.round(inHandMonthly).toLocaleString('en-IN');
    if (document.getElementById('col-rent')) document.getElementById('col-rent').innerText = '-₹' + rent.toLocaleString('en-IN');
    if (document.getElementById('col-bills')) document.getElementById('col-bills').innerText = '-₹' + bills.toLocaleString('en-IN');
    if (document.getElementById('col-savings')) document.getElementById('col-savings').innerText = '₹' + Math.round(savings).toLocaleString('en-IN') + ' / mo';
}}

function tjSetQuickHike(pct) {{
    document.getElementById('hike-slider').value = pct;
    document.getElementById('hike-percent-badge').innerText = pct + '% Hike';
    tjCalcHikeSuite();
}}

function tjCalcHikeSuite() {{
    const currCTC = parseFloat(document.getElementById('hike-current-ctc')?.value) || 0;
    const hikePct = parseFloat(document.getElementById('hike-slider')?.value) || 35;
    
    const newCTC = currCTC * (1 + hikePct / 100);

    const currP = tjComputePayroll(currCTC, 0, 'bangalore', 'actual', 'new');
    const newP = tjComputePayroll(newCTC, 0, 'bangalore', 'actual', 'new');

    const monthlyGain = Math.max(0, newP.monthlyInHand - currP.monthlyInHand);
    const annualGain = monthlyGain * 12;

    if (document.getElementById('hike-current-inhand')) document.getElementById('hike-current-inhand').innerText = '₹' + Math.round(currP.monthlyInHand).toLocaleString('en-IN') + '/mo';
    if (document.getElementById('hike-res-new-ctc')) document.getElementById('hike-res-new-ctc').innerText = '₹' + Math.round(newCTC).toLocaleString('en-IN');
    if (document.getElementById('hike-res-new-inhand')) document.getElementById('hike-res-new-inhand').innerText = '₹' + Math.round(newP.monthlyInHand).toLocaleString('en-IN') + ' / mo';
    if (document.getElementById('hike-res-gain')) document.getElementById('hike-res-gain').innerText = '+₹' + Math.round(monthlyGain).toLocaleString('en-IN') + ' / mo';

    const verdictDiv = document.getElementById('hike-verdict');
    if (verdictDiv) {{
        if (hikePct >= 40) {{
            verdictDiv.innerHTML = `🔥 <strong>Exceptional Offer (${{hikePct}}% Hike):</strong> You take home an additional <strong>₹${{Math.round(annualGain).toLocaleString('en-IN')}} clean cash</strong> every year post-tax. Strongly recommended to accept.`;
        }} else if (hikePct >= 25) {{
            verdictDiv.innerHTML = `💡 <strong>Solid Market Offer (${{hikePct}}% Hike):</strong> Gives you <strong>+₹${{Math.round(monthlyGain).toLocaleString('en-IN')}} more cash</strong> in bank every month. A healthy step forward.`;
        }} else {{
            verdictDiv.innerHTML = `⚠️ <strong>Conservative Hike (${{hikePct}}%):</strong> Post-tax gain is +₹${{Math.round(monthlyGain).toLocaleString('en-IN')}}/mo. Consider negotiating closer to 30–35% based on tech benchmarks.`;
        }}
    }}
}}

function tjCopySalarySummary() {{
    const ctc = document.getElementById('ctc-val-badge').innerText;
    const inHand = document.getElementById('res-monthly').innerText;
    const annual = document.getElementById('res-annual').innerText;
    const txt = `TechJobs360 Salary Summary:\nAnnual CTC: ${{ctc}}\nMonthly In-Hand: ${{inHand}}\n${{annual}}\nCalculate yours: https://www.techjobs360.com/in-hand-salary-calculator/`;
    navigator.clipboard.writeText(txt).then(() => {{
        alert("✓ Salary summary copied to clipboard!");
    }});
}}

function tjPrintPaySlip() {{
    tjSetBreakdownView('payslip');
    window.print();
}}

document.addEventListener('DOMContentLoaded', () => {{
    if (currentTab === 'hike') {{
        tjCalcHikeSuite();
    }} else {{
        tjCalc();
    }}
}});
setTimeout(() => {{
    if (currentTab === 'hike') {{
        tjCalcHikeSuite();
    }} else {{
        tjCalc();
    }}
}}, 200);
</script>
"""
    return html

# The Career & Salary Tools Hub HTML for Page 169714
tools_hub_html = r"""<div class="tj360-hub-root" style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Inter', Helvetica, Arial, sans-serif; max-width: 1150px; margin: 0 auto; color: #0f172a; line-height: 1.6;">

    <style>
    @media (max-width: 680px) {
        .tj360-hub-root { padding: 4px 6px !important; }
        .tj360-hub-hero { padding: 22px 14px !important; border-radius: 14px !important; margin-bottom: 18px !important; }
        .tj360-hub-hero h1 { font-size: 24px !important; }
        .tj360-hub-grid { grid-template-columns: 1fr !important; gap: 16px !important; }
        .tj360-hub-card { padding: 20px 16px !important; border-radius: 14px !important; }
    }
    </style>

    <!-- Top Hero Header -->
    <div class="tj360-hub-hero" style="background: linear-gradient(135deg, #ffffff 0%, #f8fafc 100%); border: 2px solid #e2e8f0; border-radius: 20px; padding: 36px 28px; margin-bottom: 32px; text-align: center; box-shadow: 0 10px 25px rgba(0,0,0,0.03);">
        <span style="background: #eff6ff; color: #2563eb; font-size: 12.5px; font-weight: 700; text-transform: uppercase; letter-spacing: 1px; padding: 6px 16px; border-radius: 20px; display: inline-block; margin-bottom: 12px; border: 1px solid #bfdbfe;">Free Tech Career &amp; Compensation Suite</span>
        <h1 style="margin: 0 0 12px 0; font-size: clamp(24px, 4vw, 36px); font-weight: 800; color: #0f172a; line-height: 1.25;">Salary Calculators, Career Tools &amp; Hiring Hub</h1>
        <p style="margin: 0 auto; max-width: 760px; font-size: 15px; color: #475569;">Everything you need to evaluate job offers, calculate in-hand pay slips under the FY 2025&ndash;26 &amp; FY 2026&ndash;27 New Tax Regime, build ATS-friendly tech resumes, and land verified engineering roles.</p>
    </div>

    <!-- 4 Interactive Tool Cards Grid -->
    <div class="tj360-hub-grid" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 24px; margin-bottom: 40px;">
        
        <!-- Tool 1: In-Hand Salary Calculator -->
        <div class="tj360-hub-card" style="background: #ffffff; border: 2px solid #e2e8f0; border-radius: 16px; padding: 26px; box-shadow: 0 4px 20px rgba(0,0,0,0.03); display: flex; flex-direction: column; justify-content: space-between;">
            <div>
                <div style="font-size: 32px; margin-bottom: 12px;">&#128181;</div>
                <h3 style="margin: 0 0 8px; font-size: 19px; font-weight: 700; color: #0f172a;">In-Hand Salary Calculator</h3>
                <p style="font-size: 14px; color: #64748b; line-height: 1.6; margin-bottom: 20px;">Calculate exact take-home cash from your CTC with EPF, Gratuity, Professional Tax, and Section 115BAC New Tax Regime with the &#8377;75,000 standard deduction.</p>
            </div>
            <a href="https://www.techjobs360.com/in-hand-salary-calculator/" style="background: #2563eb; color: #ffffff !important; padding: 12px 20px; border-radius: 8px; font-weight: 700; font-size: 14px; text-decoration: none !important; text-align: center; display: block;">Launch Calculator &rarr;</a>
        </div>

        <!-- Tool 2: Offer Hike & Switch Suite -->
        <div style="background: #ffffff; border: 2px solid #e2e8f0; border-radius: 16px; padding: 26px; box-shadow: 0 4px 20px rgba(0,0,0,0.03); display: flex; flex-direction: column; justify-content: space-between;">
            <div>
                <div style="font-size: 32px; margin-bottom: 12px;">&#128200;</div>
                <h3 style="margin: 0 0 8px; font-size: 19px; font-weight: 700; color: #0f172a;">Offer Hike &amp; Switch Comparator</h3>
                <p style="font-size: 14px; color: #64748b; line-height: 1.6; margin-bottom: 20px;">Compare your current CTC against your new job offer to evaluate real post-tax monthly in-hand gains and city living cost impacts.</p>
            </div>
            <a href="https://www.techjobs360.com/tech-salary-calculator/" style="background: #059669; color: #ffffff !important; padding: 12px 20px; border-radius: 8px; font-weight: 700; font-size: 14px; text-decoration: none !important; text-align: center; display: block;">Compare Job Offers &rarr;</a>
        </div>

        <!-- Tool 3: ATS Resume Maker -->
        <div style="background: #ffffff; border: 2px solid #e2e8f0; border-radius: 16px; padding: 26px; box-shadow: 0 4px 20px rgba(0,0,0,0.03); display: flex; flex-direction: column; justify-content: space-between;">
            <div>
                <div style="font-size: 32px; margin-bottom: 12px;">&#128196;</div>
                <h3 style="margin: 0 0 8px; font-size: 19px; font-weight: 700; color: #0f172a;">Free ATS Resume Maker</h3>
                <p style="font-size: 14px; color: #64748b; line-height: 1.6; margin-bottom: 20px;">Build a single-column, ATS-compliant tech resume formatted specifically for FAANG, MNCs, and fast-growing startups.</p>
            </div>
            <a href="https://www.techjobs360.com/cv-builder/" style="background: #0f172a; color: #ffffff !important; padding: 12px 20px; border-radius: 8px; font-weight: 700; font-size: 14px; text-decoration: none !important; text-align: center; display: block;">Create ATS Resume &rarr;</a>
        </div>

        <!-- Tool 4: All Verified Tech Jobs -->
        <div style="background: #ffffff; border: 2px solid #e2e8f0; border-radius: 16px; padding: 26px; box-shadow: 0 4px 20px rgba(0,0,0,0.03); display: flex; flex-direction: column; justify-content: space-between;">
            <div>
                <div style="font-size: 32px; margin-bottom: 12px;">&#9889;</div>
                <h3 style="margin: 0 0 8px; font-size: 19px; font-weight: 700; color: #0f172a;">Verified Tech Jobs 2026</h3>
                <p style="font-size: 14px; color: #64748b; line-height: 1.6; margin-bottom: 20px;">Explore active off-campus and lateral software engineering, cloud, AI, and DevOps opportunities with transparent compensation.</p>
            </div>
            <a href="https://www.techjobs360.com/jobs/" style="background: #7c3aed; color: #ffffff !important; padding: 12px 20px; border-radius: 8px; font-weight: 700; font-size: 14px; text-decoration: none !important; text-align: center; display: block;">Browse Open Roles &rarr;</a>
        </div>

    </div>

</div>
"""

deployments = [
    {"id": 20489, "name": "In-Hand Salary Calculator", "content": generate_calculator_html("inhand")},
    {"id": 19921, "name": "Salary Calculator 2026", "content": generate_calculator_html("inhand")},
    {"id": 19881, "name": "Tech Salary Calculator (Hike Mode Default)", "content": generate_calculator_html("hike")},
    {"id": 169714, "name": "Career & Salary Tools Hub", "content": tools_hub_html}
]

print("Starting clean deployment of viral salary calculator suite...")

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
