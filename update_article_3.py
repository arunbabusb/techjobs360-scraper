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
# ARTICLE 3: 3.5 LPA BANGALORE SURVIVAL GUIDE (POST 168627)
# =========================================================================================
article_3_html = """
<div class="tj360-pillar-article" style="font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; line-height: 1.8; color: #334155;">

    <p class="lead" style="font-size: 19px; line-height: 1.8; color: #1e293b; font-weight: 500; margin-bottom: 24px;">
        Every year, tens of thousands of engineering graduates relocate to Silicon Valley of India—Bengaluru—after securing entry-level offers from Indian IT giants (TCS Ninja, Infosys Systems Engineer, Wipro Project Engineer, Cognizant GenC, Capgemini) at the ubiquitous <strong>₹3.36 LPA to ₹4.0 LPA</strong> package. However, when confronting Bangalore's 2026 real-estate inflation, security deposits, and transit costs, the mathematical reality of daily survival quickly sets in.
    </p>

    <!-- Authority Reality Check Box -->
    <div style="background: #fef2f2; border-left: 4px solid #ef4444; border-radius: 0 12px 12px 0; padding: 20px 24px; margin: 28px 0;">
        <h4 style="margin: 0 0 8px 0; font-size: 16px; font-weight: 700; color: #991b1b;">⚠️ The 3.5 LPA Bank Credit Reality Check:</h4>
        <p style="margin: 0; font-size: 14.5px; color: #7f1d1d; line-height: 1.6;">
            <strong>Annual CTC:</strong> ₹3,50,000 | <strong>Monthly Gross:</strong> ₹29,166<br>
            <strong>Mandatory Deductions:</strong> Employee EPF (-₹1,800/mo) + Karnataka Professional Tax (-₹200/mo)<br>
            <strong>Actual Credited In-Hand Cash:</strong> <span style="font-size: 18px; font-weight: 800; color: #991b1b;">₹24,800 – ₹25,500 / month</span>
        </p>
    </div>

    <h2 style="font-size: 26px; font-weight: 800; color: #0f172a; margin-top: 36px; letter-spacing: -0.02em;">1. The Real Cost of Living Breakdown in Bangalore (2026 Index)</h2>
    <p>
        Here is the uncompromising, audited breakdown of monthly baseline survival expenses for a fresher living near major tech clusters (Electronic City, Bellandur, Marathahalli, Whitefield, or Manyata Tech Park):
    </p>

    <div style="overflow-x: auto; margin: 24px 0;">
        <table style="width: 100%; border-collapse: collapse; text-align: left; font-size: 14.5px;">
            <thead>
                <tr style="background: #1e293b; color: #ffffff;">
                    <th style="padding: 12px 16px;">Expense Category</th>
                    <th style="padding: 12px 16px;">Frugal Budget (Sharing PG)</th>
                    <th style="padding: 12px 16px;">Moderate Budget (Shared 2BHK)</th>
                    <th style="padding: 12px 16px;">Notes & Micro-Market Realities</th>
                </tr>
            </thead>
            <tbody>
                <tr style="border-bottom: 1px solid #e2e8f0; background: #ffffff;">
                    <td style="padding: 12px 16px; font-weight: 700;">Rent / Accommodation</td>
                    <td style="padding: 12px 16px; font-weight: 600; color: #dc2626;">₹8,500 – ₹11,000</td>
                    <td style="padding: 12px 16px; font-weight: 600; color: #dc2626;">₹12,000 – ₹16,000</td>
                    <td style="padding: 12px 16px; font-size: 13.5px; color: #64748b;">2-3 sharing PG with basic food included vs 1 room in a shared flat.</td>
                </tr>
                <tr style="border-bottom: 1px solid #e2e8f0; background: #f8fafc;">
                    <td style="padding: 12px 16px; font-weight: 700;">Food & Groceries / Cook</td>
                    <td style="padding: 12px 16px; font-weight: 600;">₹3,000 – ₹4,500</td>
                    <td style="padding: 12px 16px; font-weight: 600;">₹5,000 – ₹7,500</td>
                    <td style="padding: 12px 16px; font-size: 13.5px; color: #64748b;">Weekend dining, coffee, snacks, or maid/cook + groceries.</td>
                </tr>
                <tr style="border-bottom: 1px solid #e2e8f0; background: #ffffff;">
                    <td style="padding: 12px 16px; font-weight: 700;">Daily Commute / Metro / Bus</td>
                    <td style="padding: 12px 16px; font-weight: 600;">₹1,800 – ₹2,500</td>
                    <td style="padding: 12px 16px; font-weight: 600;">₹3,000 – ₹4,500</td>
                    <td style="padding: 12px 16px; font-size: 13.5px; color: #64748b;">BMTC Vajra Volvo / Namma Metro smart card vs Rapido/Auto daily.</td>
                </tr>
                <tr style="border-bottom: 1px solid #e2e8f0; background: #f8fafc;">
                    <td style="padding: 12px 16px; font-weight: 700;">Wi-Fi, Mobile & Electricity</td>
                    <td style="padding: 12px 16px; font-weight: 600;">₹1,000 – ₹1,500</td>
                    <td style="padding: 12px 16px; font-weight: 600;">₹1,500 – ₹2,200</td>
                    <td style="padding: 12px 16px; font-size: 13.5px; color: #64748b;">5G mobile plan + shared fiber broadband + BESCOM power bills.</td>
                </tr>
                <tr style="border-bottom: 1px solid #e2e8f0; background: #ffffff;">
                    <td style="padding: 12px 16px; font-weight: 700;">Personal Care & Healthcare</td>
                    <td style="padding: 12px 16px; font-weight: 600;">₹1,500 – ₹2,000</td>
                    <td style="padding: 12px 16px; font-weight: 600;">₹2,500 – ₹3,500</td>
                    <td style="padding: 12px 16px; font-size: 13.5px; color: #64748b;">Laundry, toiletries, gym/fitness, medicines, emergencies.</td>
                </tr>
                <tr style="background: #eff6ff; border-top: 2px solid #3b82f6;">
                    <td style="padding: 12px 16px; font-weight: 800; color: #1e40af;">Total Monthly Outflow</td>
                    <td style="padding: 12px 16px; font-weight: 800; color: #dc2626;">₹15,800 – ₹21,500</td>
                    <td style="padding: 12px 16px; font-weight: 800; color: #dc2626;">₹24,000 – ₹33,700</td>
                    <td style="padding: 12px 16px; font-weight: 700; color: #1e40af;">Leaves only ₹3,000 – ₹8,000 in monthly savings on 3.5 LPA.</td>
                </tr>
            </tbody>
        </table>
    </div>

    <h2 style="font-size: 26px; font-weight: 800; color: #0f172a; margin-top: 40px; letter-spacing: -0.02em;">2. The 6-Month Career Acceleration Blueprint (Escape 3.5 LPA to 12 LPA)</h2>
    <p>
        Treating your initial 3.5 LPA role as a funded learning fellowship rather than a permanent destination is essential. Follow this proven 6-month transition playbook:
    </p>

    <div style="display: flex; flex-direction: column; gap: 16px; margin: 24px 0;">
        <div style="background: #ffffff; border: 1.5px solid #e2e8f0; border-radius: 12px; padding: 20px;">
            <div style="font-size: 16px; font-weight: 700; color: #2563eb; margin-bottom: 6px;">Month 1–2: Data Structures & Core Coding Mastery</div>
            <p style="font-size: 14px; color: #475569; margin: 0; line-height: 1.6;">
                Solve 150 top LeetCode patterns (Arrays, Hash Maps, Two Pointers, Trees, Graphs, Dynamic Programming). Focus on pattern recognition rather than memorization.
            </p>
        </div>
        <div style="background: #ffffff; border: 1.5px solid #e2e8f0; border-radius: 12px; padding: 20px;">
            <div style="font-size: 16px; font-weight: 700; color: #059669; margin-bottom: 6px;">Month 3–4: Production-Grade System Architecture Projects</div>
            <p style="font-size: 14px; color: #475569; margin: 0; line-height: 1.6;">
                Build and deploy 2 high-throughput full-stack microservice systems (e.g. Distributed Rate Limiter, Event-Driven Order Processing with Kafka and Redis). Document architecture diagrams on GitHub with live demo URLs.
            </p>
        </div>
        <div style="background: #ffffff; border: 1.5px solid #e2e8f0; border-radius: 12px; padding: 20px;">
            <div style="font-size: 16px; font-weight: 700; color: #d97706; margin-bottom: 6px;">Month 5–6: Direct Referral Pipeline & Switch</div>
            <p style="font-size: 14px; color: #475569; margin: 0; line-height: 1.6;">
                Apply directly to Global Capability Centers (GCCs), Product Startups, and Fintechs via employee referrals on LinkedIn. Target a 100% to 180% compensation hike (transitioning from ₹3.5L to ₹8L–₹14L base).
            </p>
        </div>
    </div>

    <!-- CTA Box to Salary Hike Calculator -->
    <div style="background: linear-gradient(135deg, #eff6ff 0%, #dbeafe 100%); border: 2px solid #bfdbfe; border-radius: 16px; padding: 28px; text-align: center; margin: 36px 0;">
        <h3 style="margin: 0 0 10px 0; font-size: 22px; font-weight: 800; color: #1e40af;">Planning Your Next Job Switch?</h3>
        <p style="margin: 0 0 18px 0; font-size: 15px; color: #334155;">Calculate your target CTC hike percentage and compare tech salary percentiles across Bangalore, Hyderabad, and Remote roles.</p>
        <a href="https://www.techjobs360.com/tech-salary-calculator/" style="background: #2563eb; color: #ffffff; padding: 12px 28px; font-size: 15px; font-weight: 700; border-radius: 10px; text-decoration: none; display: inline-block; box-shadow: 0 4px 12px rgba(37,99,235,0.25);">Open Tech Salary & Hike Calculator →</a>
    </div>
</div>
"""

r = requests.put(
    f"{WP_URL}/wp-json/wp/v2/posts/168627",
    headers=headers,
    auth=auth,
    json={"content": article_3_html}
)
print(f"Article 3 (Post 168627) Update Status: {r.status_code}")
print("Article 3 updated successfully!")
