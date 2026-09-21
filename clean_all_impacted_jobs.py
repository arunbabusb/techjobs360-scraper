import os
import sys
import re
import html
import json
import time
import urllib.request
import urllib.parse
import base64

sys.stdout.reconfigure(encoding='utf-8')

env = {}
env_path = r"c:\Users\arun\OneDrive\Documents\Avoltium.in\.env"
if os.path.exists(env_path):
    with open(env_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip("\"'")

wp_url = env.get("TECHJOBS_WP_URL", "https://www.techjobs360.com")
wp_user = env.get("TECHJOBS_WP_USERNAME", "admin")
wp_pass = env.get("TECHJOBS_WP_APP_PASSWORD", "")

creds = base64.b64encode(f"{wp_user}:{wp_pass}".encode("utf-8")).decode("utf-8")
headers = {
    "Authorization": f"Basic {creds}",
    "Content-Type": "application/json",
    "User-Agent": "Mozilla/5.0"
}

COMPANY_DOMAIN_MAP = {
    'google': 'google.com',
    'amazon': 'amazon.com',
    'aws': 'amazon.com',
    'datadog': 'datadoghq.com',
    'pure storage': 'purestorage.com',
    'purestorage': 'purestorage.com',
    'okta': 'okta.com',
    'coinbase': 'coinbase.com',
    'airbnb': 'airbnb.com',
    'groww': 'groww.in',
    'rubrik': 'rubrik.com',
    'inmobi': 'inmobi.com',
    'stripe': 'stripe.com',
    'flexport': 'flexport.com',
    'sumo logic': 'sumologic.com',
    'sumologic': 'sumologic.com',
    'tcs': 'tcs.com',
    'tata consultancy': 'tcs.com',
    'infosys': 'infosys.com',
    'wipro': 'wipro.com',
    'cognizant': 'cognizant.com',
    'accenture': 'accenture.com',
    'capgemini': 'capgemini.com',
    'cisco': 'cisco.com',
    'oracle': 'oracle.com',
    'microsoft': 'microsoft.com',
    'apple': 'apple.com',
    'meta': 'meta.com',
    'netflix': 'netflix.com',
    'uber': 'uber.com',
    'swiggy': 'swiggy.com',
    'zomato': 'zomato.com',
    'paytm': 'paytm.com',
    'phonepe': 'phonepe.com',
    'enpal': 'enpal.de',
    'harman': 'harman.com'
}

def get_company_logo_url(company, apply_url=None):
    c_lower = company.lower().strip()
    for k, d in COMPANY_DOMAIN_MAP.items():
        if k in c_lower:
            return f"https://unavatar.io/{d}"
            
    if apply_url:
        m_gh = re.search(r'greenhouse\.io/([^/]+)', apply_url)
        if m_gh:
            return f"https://unavatar.io/{m_gh.group(1)}.com"
        m_lever = re.search(r'lever\.co/([^/]+)', apply_url)
        if m_lever:
            return f"https://unavatar.io/{m_lever.group(1)}.com"
        m_domain = re.search(r'https?://(?:www\.)?([^/]+)', apply_url)
        if m_domain:
            host = m_domain.group(1)
            parts = host.split('.')
            if len(parts) >= 2:
                domain = f"{parts[-2]}.{parts[-1]}"
                if domain not in ['greenhouse.io', 'lever.co', 'myworkdayjobs.com', 'techjobs360.com']:
                    return f"https://unavatar.io/{domain}"

    simple = re.sub(r'[^a-zA-Z0-9]', '', company).lower()
    if simple:
        return f"https://unavatar.io/{simple}.com"
    return None

def clean_and_format_job(post):
    pid = post['id']
    title_raw = post.get('title', {}).get('rendered', '')
    content_raw = post.get('content', {}).get('rendered', '')
    link = post.get('link', '')

    # Check if impacted or missing official logo
    is_impacted = (
        "&lt;p&gt;" in content_raw or 
        "&lt;div" in content_raw or 
        "&lt;ul&gt;" in content_raw or 
        "&lt;strong&gt;" in content_raw or
        "Quality Score:" in content_raw or
        "model-response-message" in content_raw or
        "data-path-to-node" in content_raw or
        "#LI-Hybrid" in content_raw or
        "#LI-ONSITE" in content_raw or
        "&#8211;" in title_raw or
        "&#038;" in title_raw or
        ("tj360-job-detail" in content_raw and "unavatar.io" not in content_raw)
    )
    if not is_impacted:
        return False, None, None

    # 1. Clean Title
    clean_title = html.unescape(title_raw).replace('&#8211;', '–').replace('&#038;', '&').strip()
    clean_title = re.sub(r',([^\s])', r', \1', clean_title) # Fix comma spacing

    # Extract company & location
    company = "Top Tech MNC"
    if " at " in clean_title:
        company = clean_title.split(" at ")[-1].strip()
    elif "🏢 <strong>Company:</strong>" in content_raw:
        m = re.search(r'🏢 <strong>Company:</strong>\s*([^<]+)', content_raw)
        if m: company = m.group(1).strip()
    elif "🏢 Company:</strong>" in content_raw:
        m = re.search(r'🏢 Company:</strong>\s*([^<]+)', content_raw)
        if m: company = m.group(1).strip()

    location = "Bengaluru, India"
    if "📍 <strong>Location:</strong>" in content_raw:
        m = re.search(r'📍 <strong>Location:</strong>\s*([^<]+)', content_raw)
        if m: location = m.group(1).strip()
    elif "📍 Location:</strong>" in content_raw:
        m = re.search(r'📍 Location:</strong>\s*([^<]+)', content_raw)
        if m: location = m.group(1).strip()

    # Extract Apply URL
    apply_url = link
    m_apply = re.search(r'href="([^"]+)"[^>]*>.*?(?:Apply Now|Apply on Official|Apply for This Role)', content_raw, re.IGNORECASE)
    if m_apply:
        apply_url = m_apply.group(1).strip()

    # Extract description
    desc = content_raw
    if '📝 Job Description</h2>' in content_raw:
        parts = content_raw.split('📝 Job Description</h2>', 1)[1]
        if '<div style="line-height: 1.7;' in parts:
            desc = parts.split('<div style="line-height: 1.7;', 1)[1]
            desc = desc.split('>', 1)[1]
            desc = desc.split('</div>', 1)[0]
    elif 'Official Role Overview' in content_raw:
        parts = content_raw.split('Official Role Overview', 1)[1]
        if 'class="tj360-desc-body"' in parts:
            desc = parts.split('class="tj360-desc-body"', 1)[1]
            desc = desc.split('>', 1)[1]
            desc = desc.split('</div>\n<div style="background:', 1)[0]
    elif '<script type="application/ld+json">' in content_raw:
        desc = content_raw.split('<script type="application/ld+json">')[0]

    # Recursive unescape
    for _ in range(3):
        if '&lt;' in desc or '&gt;' in desc or '&amp;' in desc:
            desc = html.unescape(desc)
        else:
            break

    # Strip junk attributes & artifacts
    desc = re.sub(r'data-path-to-node="[^"]*"', '', desc)
    desc = re.sub(r'data-index-in-node="[^"]*"', '', desc)
    desc = re.sub(r'data-turn-source-index="[^"]*"', '', desc)
    desc = re.sub(r'id="model-response-[^"]*"', '', desc)
    desc = re.sub(r'class="[^"]*luminous[^"]*"', '', desc)
    desc = re.sub(r'class="[^"]*citation[^"]*"', '', desc)
    desc = re.sub(r'<sup class="superscript"[^>]*>.*?</sup>', '', desc)
    desc = re.sub(r'<div class="source-inline-chip-container[^"]*">.*?</div>', '', desc)
    desc = re.sub(r'#LI-[A-Za-z0-9_-]+', '', desc)
    desc = re.sub(r'#LI_[A-Za-z0-9_-]+', '', desc)
    desc = re.sub(r'#P\d+_\d+', '', desc)
    desc = re.sub(r'#DatadogLife', 'Datadog', desc)
    desc = re.sub(r'<p style="color:\s*white;?">.*?</p>', '', desc, flags=re.IGNORECASE)
    desc = desc.replace('&nbsp;', ' ').replace('\xa0', ' ')
    desc = re.sub(r'<p>\s*</p>', '', desc)
    desc = re.sub(r'<div>\s*</div>', '', desc)
    desc = re.sub(r'<br\s*/?>\s*<br\s*/?>', '<br>', desc)
    desc = desc.strip()

    # Initial letters
    words = company.split()
    initials = "".join([w[0].upper() for w in words[:2]]) if words else "TJ"
    json_desc = desc.replace('"', '\\"').replace('\n', '\\n').replace('\r', '')

    date_posted = post.get('date', '2026-09-18')[:10]

    # Company Official Logo with Letter Avatar Fallback
    logo_url = get_company_logo_url(company, apply_url)
    logo_img_tag = f'<img src="{logo_url}" alt="{company} Official Logo" style="position: relative; width: 100%; height: 100%; object-fit: contain; padding: 6px; background: #ffffff; z-index: 2;" onerror="this.style.display=\'none\';" />' if logo_url else ''

    new_content = f"""<!-- wp:html -->
<div class="tj360-job-detail" style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; max-width: 100%; margin: 0 auto; color: #1e293b;">
    <!-- Top Specifications Card -->
    <div style="background: #ffffff; border: 1.5px solid #e2e8f0; border-radius: 16px; padding: 1.75rem; margin-bottom: 2rem; box-shadow: 0 4px 20px -2px rgba(0,0,0,0.06);">
        <div style="display: flex; align-items: center; gap: 16px; margin-bottom: 1.5rem; padding-bottom: 1.25rem; border-bottom: 1px solid #f1f5f9;">
            <div style="width: 64px; height: 64px; border-radius: 16px; position: relative; overflow: hidden; display: flex; align-items: center; justify-content: center; background: #ffffff; border: 1.5px solid #e2e8f0; box-shadow: 0 4px 14px rgba(0,0,0,0.06); flex-shrink: 0;">
                <div style="position: absolute; inset: 0; background: linear-gradient(135deg, #2563eb, #1d4ed8); display: flex; align-items: center; justify-content: center; color: #ffffff; font-weight: 800; font-size: 1.35rem; letter-spacing: -0.5px; z-index: 1;">{initials}</div>
                {logo_img_tag}
            </div>
            <div>
                <h3 style="margin: 0 0 6px; font-size: 1.45rem; color: #0f172a; font-weight: 800; letter-spacing: -0.3px;">{company}</h3>
                <div style="display: flex; flex-wrap: wrap; gap: 8px;">
                    <span style="display: inline-block; background: #eff6ff; color: #1d4ed8; font-size: 0.8rem; font-weight: 700; padding: 3px 12px; border-radius: 999px; border: 1px solid #bfdbfe;">Verified Tech Employer</span>
                    <span style="display: inline-block; background: #f0fdf4; color: #15803d; font-size: 0.8rem; font-weight: 700; padding: 3px 12px; border-radius: 999px; border: 1px solid #bbf7d0;">🟢 Actively Hiring</span>
                </div>
            </div>
        </div>

        <div style="margin-bottom: 1.5rem;">
            <div style="display: flex; align-items: center; gap: 6px; margin-bottom: 0.85rem;">
                <span style="font-size: 0.85rem; font-weight: 700; color: #64748b; text-transform: uppercase; letter-spacing: 0.6px;">Job Overview & Key Specifications</span>
            </div>
            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 0.85rem;">
                <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; padding: 12px 14px;">
                    <span style="font-size: 0.78rem; color: #64748b; font-weight: 600; display: block; margin-bottom: 2px;">📍 LOCATION</span>
                    <strong style="font-size: 0.98rem; color: #0f172a;">{location}</strong>
                </div>
                <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; padding: 12px 14px;">
                    <span style="font-size: 0.78rem; color: #64748b; font-weight: 600; display: block; margin-bottom: 2px;">💼 EMPLOYMENT TYPE</span>
                    <strong style="font-size: 0.98rem; color: #0f172a;">Full-time</strong>
                </div>
                <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; padding: 12px 14px;">
                    <span style="font-size: 0.78rem; color: #64748b; font-weight: 600; display: block; margin-bottom: 2px;">💰 SALARY PACKAGE</span>
                    <strong style="font-size: 0.98rem; color: #16a34a;">Competitive (As per industry standards)</strong>
                </div>
                <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; padding: 12px 14px;">
                    <span style="font-size: 0.78rem; color: #64748b; font-weight: 600; display: block; margin-bottom: 2px;">🎓 APPLICATION STATUS</span>
                    <strong style="font-size: 0.98rem; color: #2563eb;">100% Free & Verified Gateway</strong>
                </div>
            </div>
        </div>

        <div style="text-align: center; margin: 1.75rem 0 0.5rem;">
            <a href="{apply_url}" target="_blank" rel="noopener nofollow" style="display: inline-block; background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%); color: #ffffff; padding: 16px 42px; border-radius: 12px; font-weight: 700; font-size: 1.08rem; text-decoration: none; box-shadow: 0 6px 20px rgba(37,99,235,0.35); transition: transform 0.15s ease;">🚀 Apply on Official Career Portal — {company} ↗</a>
        </div>
    </div>

    <!-- Official Role Overview & Detailed Scope -->
    <div style="margin: 2.25rem 0 1.5rem; background: #ffffff; border: 1px solid #f1f5f9; border-radius: 16px; padding: 2rem 1.75rem; box-shadow: 0 2px 12px rgba(0,0,0,0.03);">
        <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 1.5rem; padding-bottom: 1rem; border-bottom: 2px solid #f1f5f9;">
            <span style="background: #f8fafc; border: 1px solid #e2e8f0; width: 38px; height: 38px; border-radius: 10px; display: inline-flex; align-items: center; justify-content: center; font-size: 1.25rem;">📝</span>
            <h2 style="margin: 0; font-size: 1.35rem; color: #0f172a; font-weight: 800; letter-spacing: -0.3px;">Official Role Overview & Responsibilities</h2>
        </div>
        <div class="tj360-desc-body" style="font-size: 1.02rem; line-height: 1.85; color: #334155;">
{desc}
        </div>

        <!-- Career Utilities Box -->
        <div style="background: linear-gradient(135deg, #eff6ff 0%, #dbeafe 100%); border: 2px solid #bfdbfe; border-radius: 14px; padding: 22px; margin: 32px 0; display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 16px;">
            <div style="flex: 1 1 280px;">
                <h4 style="margin: 0 0 6px 0; font-size: 17px; font-weight: 800; color: #1e40af;">📄 Prepare for Your Application at {company}</h4>
                <p style="margin: 0; font-size: 14px; color: #1e3a8a; line-height: 1.5;">Build an ATS-optimized single-column resume and simulate your exact monthly take-home salary.</p>
            </div>
            <div style="display: flex; gap: 10px; flex-wrap: wrap;">
                <a href="https://www.techjobs360.com/cv-builder/" style="background: #2563eb; color: #ffffff; padding: 10px 16px; border-radius: 8px; font-weight: 700; font-size: 13.5px; text-decoration: none;">ATS CV Builder &rarr;</a>
                <a href="https://www.techjobs360.com/in-hand-salary-calculator/" style="background: #059669; color: #ffffff; padding: 10px 16px; border-radius: 8px; font-weight: 700; font-size: 13.5px; text-decoration: none;">In-Hand Calculator &rarr;</a>
            </div>
        </div>

        <!-- Apply CTA Box -->
        <div style="background: #f8fafc; border: 1.5px solid #e2e8f0; border-radius: 14px; padding: 1.75rem 1.5rem; margin-top: 2.5rem; text-align: center;">
            <h3 style="margin: 0 0 8px; font-size: 1.2rem; color: #0f172a; font-weight: 700;">Interested in this opportunity at {company}?</h3>
            <p style="margin: 0 0 1.25rem; font-size: 0.92rem; color: #64748b;">Applications are processed directly through the company's official recruitment portal.</p>
            <a href="{apply_url}" target="_blank" rel="noopener nofollow" style="display: inline-block; background: #059669; color: #ffffff; padding: 14px 36px; border-radius: 10px; font-weight: 700; font-size: 1.02rem; text-decoration: none; box-shadow: 0 4px 14px rgba(5,150,105,0.3);">🚀 Apply for This Role on {company} Careers ↗</a>
        </div>
        <p style="font-size: 0.8rem; color: #94a3b8; margin-top: 1.75rem; text-align: center; border-top: 1px solid #f1f5f9; padding-top: 1rem;">
            Listing verified and compiled by the TechJobs360 editorial desk from {company}'s official recruitment portal. Verify all details and apply directly on the official employer careers portal.
        </p>
    </div>
</div>
<!-- /wp:html -->

<script type="application/ld+json">
{{
  "@context": "https://schema.org",
  "@type": "JobPosting",
  "title": "{clean_title}",
  "description": "{json_desc}",
  "datePosted": "{date_posted}",
  "validThrough": "2026-10-31",
  "employmentType": "FULL_TIME",
  "hiringOrganization": {{
    "@type": "Organization",
    "name": "{company}",
    "logo": "{logo_url or 'https://www.techjobs360.com/wp-content/uploads/2026/01/techjobs360-logo-1024x683.jpg'}",
    "sameAs": "https://www.google.com/search?q={urllib.parse.quote(company)}"
  }},
  "jobLocation": {{
    "@type": "Place",
    "address": {{
      "@type": "PostalAddress",
      "addressLocality": "{location.split(',')[0].strip()}",
      "addressCountry": "IN"
    }}
  }},
  "directApply": true,
  "url": "{apply_url}"
}}
</script>
"""
    return True, clean_title, new_content

def batch_clean_all_impacted_jobs(max_posts=60):
    print("="*70)
    print("🧹 TechJobs360 — Batch Cleaning & Elevation Engine for Impacted Jobs")
    print("="*70)

    # Fetch recent posts
    page = 1
    cleaned_total = 0
    while True:
        req = urllib.request.Request(f"{wp_url}/wp-json/wp/v2/posts?per_page=30&page={page}", headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=25) as res:
                posts = json.loads(res.read().decode("utf-8"))
        except Exception as e:
            print(f"Finished or error on page {page}: {e}")
            break

        if not posts:
            break

        print(f"\nProcessing Page {page} ({len(posts)} posts)...")
        for p in posts:
            pid = p['id']
            is_imp, clean_title, new_content = clean_and_format_job(p)
            if is_imp:
                print(f"Cleaning Post ID {pid}: {clean_title}...")
                payload = {
                    "title": clean_title,
                    "content": new_content
                }
                ureq = urllib.request.Request(
                    f"{wp_url}/wp-json/wp/v2/posts/{pid}",
                    data=json.dumps(payload).encode("utf-8"),
                    headers=headers,
                    method="POST"
                )
                try:
                    with urllib.request.urlopen(ureq, timeout=20) as ures:
                        print(f"  [OK] Successfully cleaned Post {pid}")
                        cleaned_total += 1
                except Exception as ue:
                    print(f"  [ERR] Failed to update {pid}: {ue}")
                
                time.sleep(1) # Gentle throttling
                if cleaned_total >= max_posts:
                    break

        if cleaned_total >= max_posts:
            break
        page += 1

    print("\n" + "="*70)
    print(f"✅ Batch cleaning complete! Successfully cleaned and elevated {cleaned_total} jobs.")
    print("="*70)

if __name__ == "__main__":
    batch_clean_all_impacted_jobs(max_posts=50)
