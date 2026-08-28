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
# ARTICLE 2: THE ULTIMATE TECH RESUME GUIDE (POST 168943 & 168589)
# =========================================================================================
article_2_html = """
<div class="tj360-pillar-article" style="font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; line-height: 1.8; color: #334155;">

    <p class="lead" style="font-size: 19px; line-height: 1.8; color: #1e293b; font-weight: 500; margin-bottom: 24px;">
        In 2026, over <strong>98% of Fortune 500 tech enterprises</strong> and top Indian IT & Product organizations (including Google, Amazon, Microsoft, TCS, Infosys, Cognizant, and high-growth unicorns) utilize sophisticated <strong>Applicant Tracking Systems (ATS)</strong>. Understanding how modern AI parsers, semantic matchers, and recruiting algorithms read your resume is the fundamental prerequisite to landing Tier-1 interviews.
    </p>

    <!-- Authority Callout Box -->
    <div style="background: #f8fafc; border-left: 4px solid #2563eb; border-radius: 0 12px 12px 0; padding: 20px 24px; margin: 28px 0;">
        <h4 style="margin: 0 0 8px 0; font-size: 16px; font-weight: 700; color: #0f172a;">🛠️ Technical ATS Platforms Covered in this Guide:</h4>
        <p style="margin: 0; font-size: 14.5px; color: #475569; line-height: 1.6;">
            <strong>Enterprise ATS Engines:</strong> Workday, SAP SuccessFactors, Oracle Taleo, iCIMS.<br>
            <strong>Modern Product & Startup ATS:</strong> Greenhouse, Lever, Ashby, SmartRecruiters.<br>
            <strong>Parsing Architecture:</strong> LLM Vector Embeddings (Cosine Similarity), Apache Tika text extraction, Spacy NER (Named Entity Recognition).
        </p>
    </div>

    <h2 style="font-size: 26px; font-weight: 800; color: #0f172a; margin-top: 36px; letter-spacing: -0.02em;">1. How Modern ATS Engines Actually Parse Your Resume</h2>
    <p>
        Contrary to popular myth, an ATS does not just search for single static keywords. In 2026, modern applicant tracking systems operate on a multi-stage data ingestion pipeline:
    </p>

    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 18px; margin: 24px 0;">
        <div style="background: #ffffff; border: 1.5px solid #e2e8f0; border-radius: 12px; padding: 20px; box-shadow: 0 4px 12px rgba(0,0,0,0.02);">
            <div style="font-size: 16px; font-weight: 700; color: #2563eb; margin-bottom: 8px;">Step 1: Text Tokenization & Extraction</div>
            <p style="font-size: 14px; color: #475569; line-height: 1.6; margin: 0;">
                The document parser converts your PDF or DOCX file into raw plain text. Complex two-column layouts, tables, embedded graphics, or text inside images are often completely garbled or stripped during this phase.
            </p>
        </div>
        <div style="background: #ffffff; border: 1.5px solid #e2e8f0; border-radius: 12px; padding: 20px; box-shadow: 0 4px 12px rgba(0,0,0,0.02);">
            <div style="font-size: 16px; font-weight: 700; color: #059669; margin-bottom: 8px;">Step 2: Named Entity Recognition (NER)</div>
            <p style="font-size: 14px; color: #475569; line-height: 1.6; margin: 0;">
                The engine identifies structured entities: Job Titles, Companies, Employment Dates, Universities, Degrees, Programming Languages, Frameworks, and Cloud Certifications.
            </p>
        </div>
        <div style="background: #ffffff; border: 1.5px solid #e2e8f0; border-radius: 12px; padding: 20px; box-shadow: 0 4px 12px rgba(0,0,0,0.02);">
            <div style="font-size: 16px; font-weight: 700; color: #d97706; margin-bottom: 8px;">Step 3: Semantic Match & Ranking</div>
            <p style="font-size: 14px; color: #475569; line-height: 1.6; margin: 0;">
                Modern ATS tools generate vector embeddings of the Job Description and your resume, scoring the match on contextual relevance, seniority alignment, and skill depth before a recruiter ever sees it.
            </p>
        </div>
    </div>

    <h2 style="font-size: 26px; font-weight: 800; color: #0f172a; margin-top: 40px; letter-spacing: -0.02em;">2. The Google XYZ Formula: Writing High-Impact Experience Bullets</h2>
    <p>
        The gold standard for technical experience bullet points was established by Laszlo Bock (Former SVP of People Operations at Google):
    </p>

    <div style="background: #eff6ff; border: 2px solid #bfdbfe; border-radius: 14px; padding: 22px 26px; margin: 24px 0; text-align: center;">
        <span style="font-size: 14px; font-weight: 700; color: #1e40af; text-transform: uppercase; letter-spacing: 1px;">The Official Google Formula</span>
        <div style="font-size: 20px; font-weight: 800; color: #1e293b; margin-top: 6px;">
            "Accomplished <span style="color: #2563eb;">[X]</span> as measured by <span style="color: #059669;">[Y]</span>, by doing <span style="color: #d97706;">[Z]</span>"
        </div>
    </div>

    <h3 style="font-size: 20px; font-weight: 700; color: #0f172a; margin-top: 28px;">Before vs After Transformations:</h3>

    <div style="margin: 20px 0; display: flex; flex-direction: column; gap: 16px;">
        <div style="background: #ffffff; border: 1.5px solid #e2e8f0; border-radius: 12px; padding: 18px;">
            <div style="font-size: 13px; font-weight: 700; color: #dc2626; text-transform: uppercase; margin-bottom: 4px;">❌ Weak / Generic (Rejected by ATS & Recruiters):</div>
            <div style="font-size: 14.5px; color: #64748b; font-style: italic;">"Worked on backend APIs using Java and Spring Boot and improved database performance."</div>
            <div style="font-size: 13px; font-weight: 700; color: #16a34a; text-transform: uppercase; margin-top: 10px; margin-bottom: 4px;">✅ Google XYZ High-Impact Format (95%+ ATS Score):</div>
            <div style="font-size: 14.5px; color: #0f172a; font-weight: 600;">"Engineered 14 distributed REST microservices using Java 21 and Spring Boot 3, reducing API response latency by 42% (380ms → 220ms) across 1.2M daily active users by implementing Redis distributed caching and connection pool indexing."</div>
        </div>

        <div style="background: #ffffff; border: 1.5px solid #e2e8f0; border-radius: 12px; padding: 18px;">
            <div style="font-size: 13px; font-weight: 700; color: #dc2626; text-transform: uppercase; margin-bottom: 4px;">❌ Weak / Generic:</div>
            <div style="font-size: 14.5px; color: #64748b; font-style: italic;">"Responsible for deploying applications on AWS with Docker and Kubernetes."</div>
            <div style="font-size: 13px; font-weight: 700; color: #16a34a; text-transform: uppercase; margin-top: 10px; margin-bottom: 4px;">✅ Google XYZ High-Impact Format:</div>
            <div style="font-size: 14.5px; color: #0f172a; font-weight: 600;">"Architected an automated multi-region CI/CD pipeline with GitHub Actions, Terraform, and AWS EKS (Kubernetes), slashing release deployment cycles from 4 hours to 8 minutes while maintaining 99.98% production uptime."</div>
        </div>
    </div>

    <h2 style="font-size: 26px; font-weight: 800; color: #0f172a; margin-top: 40px; letter-spacing: -0.02em;">3. The Seven Deadly ATS Traps to Avoid</h2>
    <div style="overflow-x: auto; margin: 24px 0;">
        <table style="width: 100%; border-collapse: collapse; text-align: left; font-size: 14.5px;">
            <thead>
                <tr style="background: #f1f5f9; color: #0f172a; border-bottom: 2px solid #cbd5e1;">
                    <th style="padding: 12px 16px; font-weight: 700;">ATS Trap</th>
                    <th style="padding: 12px 16px; font-weight: 700;">Why It Triggers Auto-Rejection</th>
                    <th style="padding: 12px 16px; font-weight: 700;">The 2026 Solution</th>
                </tr>
            </thead>
            <tbody>
                <tr style="border-bottom: 1px solid #e2e8f0;">
                    <td style="padding: 12px 16px; font-weight: 600; color: #dc2626;">Two-Column / Canva Layouts</td>
                    <td style="padding: 12px 16px;">Parsers read left-to-right across columns, jumbling job titles with dates and descriptions.</td>
                    <td style="padding: 12px 16px; font-weight: 600; color: #16a34a;">Use clean, single-column top-to-bottom layout.</td>
                </tr>
                <tr style="border-bottom: 1px solid #e2e8f0; background: #f8fafc;">
                    <td style="padding: 12px 16px; font-weight: 600; color: #dc2626;">Skill Progress Bars / Stars</td>
                    <td style="padding: 12px 16px;">Rendered as image artifacts or SVG graphs; parsers see 0 text.</td>
                    <td style="padding: 12px 16px; font-weight: 600; color: #16a34a;">Categorized comma-separated text lists.</td>
                </tr>
                <tr style="border-bottom: 1px solid #e2e8f0;">
                    <td style="padding: 12px 16px; font-weight: 600; color: #dc2626;">Header / Footer Contact Info</td>
                    <td style="padding: 12px 16px;">Many ATS engines (e.g. Workday) ignore headers & footers entirely.</td>
                    <td style="padding: 12px 16px; font-weight: 600; color: #16a34a;">Place contact info in the main body text.</td>
                </tr>
                <tr style="border-bottom: 1px solid #e2e8f0; background: #f8fafc;">
                    <td style="padding: 12px 16px; font-weight: 600; color: #dc2626;">Non-Standard Section Titles</td>
                    <td style="padding: 12px 16px;">Creative headers like "Where I've Been" fail entity recognition.</td>
                    <td style="padding: 12px 16px; font-weight: 600; color: #16a34a;">Use standard terms: "Work Experience", "Education".</td>
                </tr>
            </tbody>
        </table>
    </div>

    <!-- CTA Box to CV Builder Tool -->
    <div style="background: linear-gradient(135deg, #eff6ff 0%, #dbeafe 100%); border: 2px solid #bfdbfe; border-radius: 16px; padding: 28px; text-align: center; margin: 36px 0;">
        <h3 style="margin: 0 0 10px 0; font-size: 22px; font-weight: 800; color: #1e40af;">Build Your 100% ATS-Compliant Resume Online</h3>
        <p style="margin: 0 0 18px 0; font-size: 15px; color: #334155;">Use our interactive, single-column ATS CV Builder with Google XYZ templates pre-loaded.</p>
        <a href="https://www.techjobs360.com/cv-builder/" style="background: #2563eb; color: #ffffff; padding: 12px 28px; font-size: 15px; font-weight: 700; border-radius: 10px; text-decoration: none; display: inline-block; box-shadow: 0 4px 12px rgba(37,99,235,0.25);">Launch Free ATS CV Builder →</a>
    </div>
</div>
"""

# Update Article 2 posts
for pid in [168943, 168589]:
    r = requests.put(
        f"{WP_URL}/wp-json/wp/v2/posts/{pid}",
        headers=headers,
        auth=auth,
        json={"content": article_2_html}
    )
    print(f"Article 2 (Post {pid}) Update Status: {r.status_code}")

print("Article 2 updated successfully!")
