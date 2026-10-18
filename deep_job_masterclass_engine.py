"""Job page body for every listing TechJobs360 publishes.

Rewritten 2026-10-18 (Arun's call: keep the guide, about 1,500 words at most).

The old template padded each page to look like a 3,000-word "masterclass":
"Official 2026 Recruitment Notice", "Verified Job Specifications", a "4-Stage
Interview Preparation Blueprint for <company>" with exact test formats, made-up
referral conversion rates, and a hard-coded "Freshers (2024-2026)" batch,
while the employer's real description was cut to 800 characters. None of those
claims were checked, and Google's job posting policy excludes misrepresentation
and its spam policy targets mass-produced pages.

Now the employer's own description leads (up to ~850 words, with a link to the
full posting when longer), and the TechJobs360 guidance after it is short,
general and labelled as general. Nothing claims to know a company's process.
The visual style is unchanged.
"""

import html as _html
import re

DESCRIPTION_WORD_LIMIT = 850

_H2 = 'style="font-size: 24px; font-weight: 800; color: #0f172a; margin-top: 44px; letter-spacing: -0.02em;"'
_CARD = 'style="background: #ffffff; border: 1.5px solid #e2e8f0; border-radius: 12px; padding: 18px 20px;"'
_CARD_TITLE = 'style="font-size: 16px; font-weight: 700; color: #0f172a; margin-bottom: 6px;"'
_CARD_TEXT = 'style="font-size: 14.5px; color: #1e293b; font-weight: 550; margin: 0; line-height: 1.6;"'
_CELL = 'style="background: #f8fafc; padding: 12px 16px; border-radius: 10px; border: 1px solid #e2e8f0;"'
_CELL_LABEL = 'style="color: #334155; font-size: 13px; font-weight: 600;"'
_CELL_VALUE = 'style="color: #0f172a; font-size: 16px; font-weight: 700;"'

_CORE = re.compile(
    r"\b(civil|structural|mechanical|electrical|instrumentation|piping|chemical|process engineer|hvac|mep|"
    r"maintenance|production engineer|manufacturing|plant|site engineer|project engineer|planning engineer|"
    r"commissioning|welding|metallurg\w*|substation|power systems?|quality control|qc engineer|design engineer)\b")
_SOFTWARE = re.compile(r"\b(software|developer|data|cloud|devops|front ?end|back ?end|full ?stack|sdet|sap|java|python|"
                       r"react|android|ios|firmware|embedded|sre|kubernetes)\b")


def _has(pattern, text):
    return re.search(pattern, text) is not None


def _domain(role_lower):
    """Skills table and interview topics for the role family. General guidance only."""
    if _CORE.search(role_lower) and not _SOFTWARE.search(role_lower):
        return {
            "name": "core engineering (civil, mechanical, electrical, process)",
            "rows": [
                ("Design & drafting tools", "AutoCAD, SolidWorks / CATIA / Creo, STAAD.Pro / ETABS (civil), ETAP (electrical)"),
                ("Engineering fundamentals", "Strength of materials, thermodynamics, fluid mechanics, circuits, as the discipline needs"),
                ("Codes & standards", "IS / BIS, ASME, IEC, API, NBC: whichever the project follows"),
                ("Site & documentation", "Drawings, P&IDs, BOQs, method statements, safety (HSE) practice"),
            ],
            "technical": "fundamentals of your discipline, a design or calculation problem, and how you would apply the relevant codes",
            "practical": "a past project: your role, the drawings or calculations you owned, and a problem you solved on site",
        }
    if _has(r"\b(devops|cloud|aws|azure|gcp|sre|site reliability|platform|infrastructure|kubernetes)\b", role_lower):
        name, langs, tools = ("cloud, DevOps and SRE", "Go, Python, Bash, Terraform (HCL)",
                              "Kubernetes, Docker, CI/CD, monitoring (Prometheus, Grafana)")
    elif _has(r"\b(data|ai|ml|machine learning|nlp|deep learning|analytics|analyst)\b", role_lower):
        name, langs, tools = ("data and AI", "Python, SQL, Scala",
                              "Spark, pandas, PyTorch / TensorFlow, Airflow, a cloud data warehouse")
    elif _has(r"\b(front ?end|react|angular|vue|ui|web)\b", role_lower):
        name, langs, tools = ("frontend", "TypeScript, JavaScript, HTML, CSS",
                              "React or another modern framework, testing tools, browser performance basics")
    elif _has(r"\b(qa|test|testing|sdet|automation)\b", role_lower):
        name, langs, tools = ("QA and test automation", "Java, Python or TypeScript",
                              "Selenium, Playwright or Cypress, API testing, CI pipelines")
    elif _has(r"\b(android|ios|mobile|flutter|react native)\b", role_lower):
        name, langs, tools = ("mobile", "Kotlin, Swift, Dart or JavaScript",
                              "Android SDK / iOS SDK, Flutter or React Native, app store release basics")
    else:
        name, langs, tools = ("software engineering", "Java, Python, Go, C# or C++",
                              "A web framework, SQL and NoSQL databases, Git, cloud basics")
    return {
        "name": name,
        "rows": [
            ("Languages", langs),
            ("Frameworks & tools", tools),
            ("Computer science basics", "Data structures, algorithms, complexity"),
            ("Ways of working", "Version control, code review, testing, reading other people's code"),
        ],
        "technical": "coding problems on arrays, strings, trees, graphs or dynamic programming, solved while you explain your thinking",
        "practical": "design and trade-off questions sized to the role: an API, a component, or a small system",
    }


def _description_html(raw_desc, apply_url):
    """The employer's description as simple, safe HTML, capped at DESCRIPTION_WORD_LIMIT words."""
    text = str(raw_desc or "")
    for _ in range(2):  # Greenhouse sends entity-encoded HTML
        if "&lt;" in text or "&amp;" in text:
            text = _html.unescape(text)
    text = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", text)
    text = re.sub(r"(?i)<li[^>]*>", "\n• ", text)
    text = re.sub(r"(?i)<br\s*/?>|</(p|div|li|h[1-6]|ul|ol|tr)>", "\n", text)
    text = _html.unescape(re.sub(r"<[^>]+>", " ", text))
    lines = [re.sub(r"\s+", " ", l).strip() for l in text.split("\n")]
    lines = [l for l in lines if l and l != "•"]

    out, words, truncated, bullets = [], 0, False, []

    def flush():
        if bullets:
            out.append('<ul style="margin: 0 0 16px 0; padding-left: 22px;">'
                       + "".join(f"<li>{_html.escape(b)}</li>" for b in bullets) + "</ul>")
            bullets.clear()

    for line in lines:
        n = len(line.split())
        if words + n > DESCRIPTION_WORD_LIMIT:
            truncated = True
            break
        words += n
        if line.startswith("•"):
            bullets.append(line.lstrip("• ").strip())
        else:
            flush()
            out.append(f"<p>{_html.escape(line)}</p>")
    flush()
    if not out:
        return "", 0
    if truncated:
        out.append(f'<p><a href="{_html.escape(apply_url, quote=True)}" target="_blank" rel="noopener nofollow">'
                   f"Read the full description on the employer's site &rarr;</a></p>")
    return "\n        ".join(out), words


def generate_3000_word_job_guide(title, company, location, salary, raw_desc, apply_url):
    """Return the HTML body for one job page (name kept for existing callers)."""
    clean_title = re.sub(r"\(.*?\)", "", title).replace("&#8211;", "-").replace("&amp;", "&").strip()
    role_name = clean_title.split(" at ")[0].strip() if " at " in clean_title else clean_title
    if not company or company == "Top Tech MNC":
        company = title.split(" at ")[-1].strip() if " at " in title else "the employer"

    e = _html.escape
    d = _domain(role_name.lower())
    disclosed = bool(re.search(r"\d", str(salary or "")))
    salary_color = "#16a34a" if disclosed else "#0f172a"
    description, desc_words = _description_html(raw_desc, apply_url)
    if not description:
        description = (f"<p>The employer's posting has the full description. Open it from the "
                       f'<a href="{e(apply_url, quote=True)}" target="_blank" rel="noopener nofollow">apply link</a>.</p>')

    skills_rows = "".join(
        f'<tr style="border-bottom: 1px solid #e2e8f0; background: {"#ffffff" if i % 2 == 0 else "#f8fafc"};">'
        f'<td style="padding: 12px 16px; font-weight: 700; color: #0f172a;">{e(a)}</td>'
        f'<td style="padding: 12px 16px;">{e(b)}</td></tr>'
        for i, (a, b) in enumerate(d["rows"]))

    return f"""<!-- wp:html -->
<div class="tj360-pillar-article google-anno-skip" data-google-anno-skip="true" style="font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; line-height: 1.85; color: #1e293b; font-weight: 550; font-size: 16.5px;">

    <div style="background: linear-gradient(135deg, #f8fafc 0%, #edf2f7 100%); border-left: 5px solid #2563eb; border-radius: 0 16px 16px 0; padding: 28px 32px; margin-bottom: 36px;">
        <span style="background: #dbeafe; color: #1e40af; font-size: 12px; font-weight: 800; text-transform: uppercase; letter-spacing: 1.5px; padding: 5px 14px; border-radius: 20px; display: inline-block; margin-bottom: 10px;">Job opening</span>
        <p style="font-size: clamp(20px, 3vw, 26px); font-weight: 800; color: #0f172a; line-height: 1.3; margin: 0 0 14px 0;">{e(role_name)} at {e(company)}</p>
        <p style="font-size: 16px; line-height: 1.8; color: #1e293b; font-weight: 600; margin: 0;">
            {e(company)} is hiring a <strong>{e(role_name)}</strong> in <strong>{e(location)}</strong>. The role details below come from the employer's posting. You apply on the employer's own site, and TechJobs360 never charges candidates.
        </p>
    </div>

    <div style="background: #ffffff; border: 2px solid #e2e8f0; border-radius: 16px; padding: 24px 28px; margin-bottom: 36px;">
        <p style="margin: 0 0 10px 0; font-size: 18px; font-weight: 800; color: #0f172a;">On this page</p>
        <ol style="margin: 0; padding-left: 22px; font-size: 15px; line-height: 2;">
            <li><a href="#section-specs" style="color: #2563eb; text-decoration: none; font-weight: 600;">Job details</a></li>
            <li><a href="#section-description" style="color: #2563eb; text-decoration: none; font-weight: 600;">Job description from {e(company)}</a></li>
            <li><a href="#section-stack" style="color: #2563eb; text-decoration: none; font-weight: 600;">Skills that usually matter</a></li>
            <li><a href="#section-interview" style="color: #2563eb; text-decoration: none; font-weight: 600;">How to prepare for the interview</a></li>
            <li><a href="#section-salary" style="color: #2563eb; text-decoration: none; font-weight: 600;">Take-home pay example</a></li>
            <li><a href="#section-faq" style="color: #2563eb; text-decoration: none; font-weight: 600;">Questions and how to apply</a></li>
        </ol>
    </div>

    <h2 id="section-specs" {_H2}>1. Job details</h2>
    <div class="tj360-spec-card google-anno-skip" data-google-anno-skip="true" style="background: #ffffff; border: 1.5px solid #e2e8f0; border-radius: 14px; padding: 24px; margin: 20px 0;">
        <div class="tj360-spec-grid google-anno-skip" data-google-anno-skip="true" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; font-size: 14.5px;">
            <div {_CELL}><span {_CELL_LABEL}>Company</span><br><strong {_CELL_VALUE}>{e(company)}</strong></div>
            <div {_CELL}><span {_CELL_LABEL}>Role</span><br><strong {_CELL_VALUE}>{e(role_name)}</strong></div>
            <div {_CELL}><span {_CELL_LABEL}>Location</span><br><strong {_CELL_VALUE}>{e(location)}</strong></div>
            <div {_CELL}><span {_CELL_LABEL}>Salary / CTC</span><br><strong style="color: {salary_color}; font-size: 16px; font-weight: 700;">{e(str(salary))}</strong></div>
            <div {_CELL}><span {_CELL_LABEL}>Experience</span><br><strong {_CELL_VALUE}>See the job description</strong></div>
            <div {_CELL}><span {_CELL_LABEL}>How to apply</span><br><strong {_CELL_VALUE}>On the employer's site</strong></div>
        </div>
    </div>

    <h2 id="section-description" {_H2}>2. Job description from {e(company)}</h2>
    <div class="tj360-job-description" style="margin: 16px 0 8px 0;">
        {description}
    </div>

    <h2 id="section-stack" {_H2}>3. Skills that usually matter in {e(d["name"])} roles</h2>
    <p>General guidance from TechJobs360, not part of {e(company)}'s posting. The job description above is what counts for this role.</p>
    <div style="overflow-x: auto; margin: 20px 0;">
        <table style="width: 100%; border-collapse: collapse; text-align: left; font-size: 14.5px;">
            <thead><tr style="background: #1e293b; color: #ffffff;"><th style="padding: 12px 16px;">Area</th><th style="padding: 12px 16px;">What to be comfortable with</th></tr></thead>
            <tbody>{skills_rows}</tbody>
        </table>
    </div>

    <h2 id="section-interview" {_H2}>4. How to prepare for a {e(role_name)} interview</h2>
    <p>Interview formats differ by company and team, so confirm the rounds with the recruiter. Most hiring loops for roles like this cover:</p>
    <div style="display: flex; flex-direction: column; gap: 16px; margin: 20px 0;">
        <div {_CARD}><div {_CARD_TITLE}>Screening</div><p {_CARD_TEXT}>A recruiter call or an online test. Read the job description twice and be ready to explain how your experience matches it.</p></div>
        <div {_CARD}><div {_CARD_TITLE}>Technical round</div><p {_CARD_TEXT}>Often {e(d["technical"])}.</p></div>
        <div {_CARD}><div {_CARD_TITLE}>Practical or design round</div><p {_CARD_TEXT}>Often {e(d["practical"])}.</p></div>
        <div {_CARD}><div {_CARD_TITLE}>Manager and behavioural round</div><p {_CARD_TEXT}>Answer with the STAR method (Situation, Task, Action, Result). Prepare two or three real stories: a hard problem you solved, a disagreement you handled, and something you learned quickly.</p></div>
    </div>

    <h2 id="section-salary" {_H2}>5. Take-home pay example (FY 2026–27, new tax regime)</h2>
    <p>An example for two common package sizes, not this job's salary. Under the new tax regime (Section 115BAC) salaried employees get a standard deduction of ₹75,000.</p>
    <div style="overflow-x: auto; margin: 20px 0;">
        <table class="google-anno-skip" data-google-anno-skip="true" style="width: 100%; border-collapse: collapse; text-align: left; font-size: 14.5px;">
            <thead><tr style="background: #1e293b; color: #ffffff;"><th style="padding: 12px 16px;">Component</th><th style="padding: 12px 16px;">Example: ₹12 LPA</th><th style="padding: 12px 16px;">Example: ₹24 LPA</th></tr></thead>
            <tbody>
                <tr style="border-bottom: 1px solid #e2e8f0; background: #ffffff;"><td style="padding: 12px 16px; font-weight: 700;">Basic salary (40% of CTC)</td><td style="padding: 12px 16px;">₹40,000 / mo</td><td style="padding: 12px 16px;">₹80,000 / mo</td></tr>
                <tr style="border-bottom: 1px solid #e2e8f0; background: #f8fafc;"><td style="padding: 12px 16px; font-weight: 700; color: #dc2626;">Employee EPF (12% of basic)</td><td style="padding: 12px 16px; color: #dc2626;">-₹4,800 / mo</td><td style="padding: 12px 16px; color: #dc2626;">-₹9,600 / mo</td></tr>
                <tr style="border-bottom: 1px solid #e2e8f0; background: #ffffff;"><td style="padding: 12px 16px; font-weight: 700; color: #dc2626;">Income tax (TDS)</td><td style="padding: 12px 16px; color: #dc2626;">-₹6,933 / mo</td><td style="padding: 12px 16px; color: #dc2626;">-₹32,450 / mo</td></tr>
                <tr style="border-bottom: 1px solid #e2e8f0; background: #f8fafc;"><td style="padding: 12px 16px; font-weight: 700; color: #dc2626;">Professional tax</td><td style="padding: 12px 16px; color: #dc2626;">-₹200 / mo</td><td style="padding: 12px 16px; color: #dc2626;">-₹200 / mo</td></tr>
                <tr style="background: #f0fdf4; border-top: 2px solid #16a34a;"><td style="padding: 12px 16px; font-weight: 800; color: #16a34a;">Approx. in-hand</td><td style="padding: 12px 16px; font-weight: 900; color: #16a34a;">₹81,344 / mo</td><td style="padding: 12px 16px; font-weight: 900; color: #16a34a;">₹1,44,304 / mo</td></tr>
            </tbody>
        </table>
    </div>
    <div class="tj360-tools-box google-anno-skip" data-google-anno-skip="true" style="background: linear-gradient(135deg, #eff6ff 0%, #dbeafe 100%); border: 2px solid #bfdbfe; border-radius: 16px; padding: 24px; text-align: center; margin: 28px 0;">
        <p style="margin: 0 0 14px 0; font-size: 15px; color: #1e293b; font-weight: 600;">Work out the take-home pay for your own offer, in either tax regime.</p>
        <a href="https://www.techjobs360.com/in-hand-salary-calculator/" style="background: #2563eb; color: #ffffff; padding: 12px 28px; font-size: 15px; font-weight: 700; border-radius: 10px; text-decoration: none; display: inline-block;">Open the salary calculator &rarr;</a>
    </div>

    <h2 id="section-faq" {_H2}>6. Questions and how to apply</h2>
    <div class="google-anno-skip" data-google-anno-skip="true" style="display: flex; flex-direction: column; gap: 18px; margin: 20px 0 36px 0;">
        <div><p style="font-size: 16.5px; font-weight: 700; color: #0f172a; margin: 0 0 6px 0;">How do I apply?</p><p {_CARD_TEXT}>Use the apply button below. It opens {e(company)}'s own application page.</p></div>
        <div><p style="font-size: 16.5px; font-weight: 700; color: #0f172a; margin: 0 0 6px 0;">Does TechJobs360 recruit for this job or charge a fee?</p><p {_CARD_TEXT}>No. We list openings from employers' career sites. {e(company)} runs the hiring, and nobody should ask you to pay to apply.</p></div>
        <div><p style="font-size: 16.5px; font-weight: 700; color: #0f172a; margin: 0 0 6px 0;">Is this job still open?</p><p {_CARD_TEXT}>We check listings against the employer's page every day and take down jobs that have closed.</p></div>
        <div><p style="font-size: 16.5px; font-weight: 700; color: #0f172a; margin: 0 0 6px 0;">Should I apply if I don't match every requirement?</p><p {_CARD_TEXT}>Usually yes, if you meet most of the core requirements and can show you learn quickly. A referral from someone on the team can help your resume get read.</p></div>
    </div>

    <div class="tj-apply google-anno-skip" data-google-anno-skip="true" style="text-align: center; margin: 40px 0 20px 0; background: #ffffff; border: 2px solid #e2e8f0; border-radius: 16px; padding: 32px;">
        <p style="margin: 0 0 16px 0; font-size: 20px; font-weight: 800; color: #0f172a;">Apply for {e(role_name)} at {e(company)}</p>
        <a href="{e(apply_url, quote=True)}" target="_blank" rel="noopener nofollow" style="background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%); color: #ffffff !important; padding: 16px 42px; border-radius: 12px; font-weight: 800; font-size: 17px; text-decoration: none; display: inline-block;">Apply on the employer's site &rarr;</a>
        <div style="font-size: 13px; color: #475569; font-weight: 600; margin-top: 12px;">Free to apply. TechJobs360 never charges candidates.</div>
    </div>

</div>
<!-- /wp:html -->"""


if __name__ == "__main__":
    sample = generate_3000_word_job_guide(
        title="Cloud Support Associate at Amazon Web Services (AWS)",
        company="Amazon Web Services (AWS)",
        location="Bengaluru, Karnataka, India",
        salary="Not disclosed by employer",
        raw_desc="<p>Amazon Web Services is hiring Cloud Support Associates.</p><ul><li>Linux</li><li>Networking</li></ul>",
        apply_url="https://amazon.jobs",
    )
    print(len(re.sub(r"<[^>]+>", " ", sample).split()), "words")
