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

_SOFTWARE = re.compile(r"\b(software|developer|data|cloud|devops|front ?end|back ?end|full ?stack|sdet|sap|java|python|"
                       r"react|android|ios|firmware|embedded|sre|kubernetes)\b")


def _has(pattern, text):
    return re.search(pattern, text) is not None


def _rows(*pairs):
    return list(pairs)


# Engineering families (11 Dec 2026, Arun: "skills tables that match the role").
# Checked in order; the first match wins, so the narrow families come first
# (a "wet etch process engineer" is a fab role, not a chemical-plant one).
_ENGINEERING = (
    (r"\b(etch|lithograph\w*|wafer|fab|semiconductor|yield|cvd|pvd|cmp|diffusion|implant|metrology|thin film|osat|cleanroom)\b",
     {"name": "semiconductor fab and process",
      "rows": _rows(("Process & equipment", "Etch, deposition (CVD / PVD), lithography, CMP, wet clean, and the tools that run them"),
                    ("Fundamentals", "Semiconductor physics, chemistry, vacuum and plasma basics"),
                    ("Methods", "SPC, DOE, FMEA, 8D and yield or defect analysis"),
                    ("Cleanroom & safety", "Cleanroom protocol, chemical and gas handling, equipment safety (SEMI S2 awareness)")),
      "technical": "process fundamentals for your module, reading SPC charts, and how you would chase a yield or defect excursion",
      "practical": "a process change or excursion you handled: the data you used, the experiment you ran and what you changed"}),
    (r"\b(asic|vlsi|rtl|verification engineer|design verification|physical design|dft|sta|analog design|analog layout|soc)\b",
     {"name": "VLSI and chip design",
      "rows": _rows(("Languages", "Verilog / SystemVerilog, UVM for verification, scripting in Python, Perl or Tcl"),
                    ("EDA tools", "Cadence and Synopsys flows: simulation, synthesis, place and route, timing"),
                    ("Fundamentals", "Digital logic, CMOS, timing (setup / hold), low-power design"),
                    ("Ways of working", "Test plans, coverage closure, bug tracking, version control")),
      "technical": "digital design and timing questions, writing or reading RTL, and verification or debug scenarios",
      "practical": "a block you designed or verified: the spec, the hardest bug and how you closed coverage or timing"}),
    (r"\b(civil|structural|site engineer|construction|geotech\w*|highway|bridge|quantity survey\w*|billing engineer|surveyor)\b",
     {"name": "civil and structural",
      "rows": _rows(("Design & drafting", "AutoCAD, Revit, STAAD.Pro, ETABS or SAFE"),
                    ("Codes", "IS 456 / IS 800, Eurocodes or ACI / AISC, whichever the project follows"),
                    ("Site & cost", "BOQ, estimation, billing, method statements, quality checks on site"),
                    ("Safety", "Site HSE practice, permits, temporary works")),
      "technical": "structural or construction fundamentals, a design check, and how you would apply the relevant code",
      "practical": "a project you worked on: what you designed, built or measured, and a problem you solved on site"}),
    (r"\b(electrical|electronics?|substation|power systems?|switchgear|transformer|pcb|circuit|hardware|instrumentation|control systems?|plc|scada|rf)\b",
     {"name": "electrical, electronics and controls",
      "rows": _rows(("Design tools", "AutoCAD Electrical or EPLAN, ETAP for power, Altium / OrCAD / KiCad for boards, LTspice for circuits"),
                    ("Fundamentals", "Circuits, power and machines, signals, protection, as the role needs"),
                    ("Codes & standards", "IEC, IEEE, IS or NEC, plus EMC and safety standards for products"),
                    ("Test & commissioning", "Test equipment, PLC / SCADA basics, commissioning and fault finding")),
      "technical": "circuit or power fundamentals, a sizing or protection calculation, and fault-finding scenarios",
      "practical": "a board, panel or system you designed, tested or commissioned, and a fault you traced"}),
    (r"\b(process engineer|chemical|refinery|petrochemical|water treatment|wastewater|oil and gas|hydrogen|electroly\w*|piping)\b",
     {"name": "process and chemical engineering",
      "rows": _rows(("Documents", "PFDs, P&IDs, datasheets, line lists"),
                    ("Tools", "Aspen HYSYS or Plus, Excel models, basic CFD or simulation where used"),
                    ("Fundamentals", "Mass and energy balances, fluid flow, heat transfer, separations"),
                    ("Safety & codes", "HAZOP, ASME / API codes, process safety management")),
      "technical": "mass and energy balances, sizing a line, pump or vessel, and process safety questions",
      "practical": "a unit or project you worked on: what you designed or improved and the numbers behind it"}),
    (r"\b(mechanical|design engineer|manufacturing|production|maintenance|tooling|cnc|quality|qc|qa engineer|automotive|hvac|mep|"
     r"plant|commissioning|welding|metallurg\w*|project engineer|planning engineer|industrial engineer|supplier|npd)\b",
     {"name": "mechanical, manufacturing and quality",
      "rows": _rows(("CAD & analysis", "SolidWorks, Creo, CATIA or NX; GD&T and tolerance stack-ups; FEA basics (ANSYS)"),
                    ("Manufacturing", "Machining, casting, sheet metal, welding and assembly processes"),
                    ("Quality tools", "PPAP, APQP, FMEA, SPC, 8D, Lean and Six Sigma"),
                    ("Codes & documents", "Drawings, BOMs, ASME / ISO standards, work instructions, safety practice")),
      "technical": "engineering fundamentals for the role, a drawing or tolerance question, and a manufacturing or quality problem",
      "practical": "a part, line or project you owned: the problem, what you changed and the measured result"}),
)

_NON_TECH = re.compile(r"\b(customer (service|support)|call cent(er|re)|sales|business development|marketing|recruit\w*|hr|"
                       r"human resources|account(ant|s)|finance|teacher|tutor|nurse|driver|delivery|"
                       r"atencion|ventas|trabaja)\b")


def _domain(role_lower):
    """Skills table and interview topics for the role family. General guidance only."""
    if not _SOFTWARE.search(role_lower):
        for pattern, family in _ENGINEERING:
            if re.search(pattern, role_lower):
                return family
        if _NON_TECH.search(role_lower):
            return {
                "name": "similar",
                "rows": _rows(("Core skills", "The skills the job description lists first; read them twice"),
                              ("Tools", "The software the description names (for example a CRM, Excel or a ticketing tool)"),
                              ("Communication", "Clear writing and speaking with customers, colleagues and managers"),
                              ("Ways of working", "Targets, reporting, and how the team measures good work")),
                "technical": "questions or a short task built around the main duties in the job description",
                "practical": "a real situation from your past work and how you handled it",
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
    elif _has(r"\b(firmware|embedded)\b", role_lower):
        name, langs, tools = ("embedded and firmware", "C, C++, a little Python for test scripts",
                              "Microcontrollers (ARM Cortex-M), RTOS basics, debuggers, oscilloscopes and logic analysers")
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


# Where the apply button really goes (11 Dec 2026). Pages used to say "the
# employer's own site" even when the link opened LinkedIn or another job board.
_BOARDS = (
    ("linkedin.com", "LinkedIn"), ("indeed.", "Indeed"), ("naukri.com", "Naukri"), ("glassdoor.", "Glassdoor"),
    ("foundit.", "foundit"), ("monsterindia.", "foundit"), ("instahyre.com", "Instahyre"), ("wellfound.com", "Wellfound"),
    ("angel.co", "Wellfound"), ("remoteok.", "Remote OK"), ("remotive.", "Remotive"), ("arbeitnow.", "Arbeitnow"),
    ("adzuna.", "Adzuna"), ("weworkremotely.", "We Work Remotely"), ("himalayas.app", "Himalayas"), ("jooble.", "Jooble"),
    ("shine.com", "Shine"), ("internshala.com", "Internshala"), ("cutshort.io", "Cutshort"), ("hirist.", "Hirist"),
    ("iimjobs.", "iimjobs"), ("jobicy.", "Jobicy"), ("workingnomads.", "Working Nomads"), ("simplyhired.", "SimplyHired"),
    ("ziprecruiter.", "ZipRecruiter"), ("google.com", "Google"),
)
_ATS = ("greenhouse.io", "lever.co", "myworkdayjobs.com", "workday.com", "ashbyhq.com", "smartrecruiters.com",
        "icims.com", "taleo.net", "successfactors.", "oraclecloud.com", "bamboohr.com", "workable.com",
        "recruitee.com", "jobvite.com", "personio.", "teamtailor.com", "breezy.hr", "freshteam.com",
        "zohorecruit.", "darwinbox.", "keka.com", "eightfold.ai", "phenompeople.com", "avature.net",
        "careers-page.com", "rippling.com", "dover.com", "pinpointhq.com", "jazzhr.com", "applytojob.com")


def apply_target(apply_url, company=""):
    """How to describe the apply link honestly. Returns short labels for the page."""
    host = re.sub(r"^www\.", "", (re.match(r"https?://([^/?#]+)", str(apply_url or ""), re.I) or [None, ""])[1].lower())
    for needle, board in _BOARDS:
        if needle in host:
            return {"kind": "board", "where": board, "button": f"Apply on {board}", "cell": f"Through {board}",
                    "sentence": f"You apply through the original posting on {board}, and TechJobs360 never charges candidates.",
                    "faq": f"Use the apply button below. It opens the original posting on {board}.",
                    "full": f"Read the full description on {board}"}
    if any(a in host for a in _ATS) or "career" in host or "jobs." in host or host.startswith("job"):
        return {"kind": "employer", "where": "the employer's careers page", "button": "Apply on the employer's careers page",
                "cell": "On the employer's careers page",
                "sentence": "You apply on the employer's own careers page, and TechJobs360 never charges candidates.",
                "faq": f"Use the apply button below. It opens {company or 'the employer'}'s own careers page.",
                "full": "Read the full description on the employer's careers page"}
    if host:
        return {"kind": "other", "where": "the original posting", "button": "Apply on the original posting",
                "cell": "On the original posting",
                "sentence": "You apply through the original posting, and TechJobs360 never charges candidates.",
                "faq": "Use the apply button below. It opens the original posting for this job.",
                "full": "Read the full description on the original posting"}
    return {"kind": "none", "where": "the original posting", "button": "Apply on the original posting",
            "cell": "On the original posting",
            "sentence": "You apply through the original posting, and TechJobs360 never charges candidates.",
            "faq": "Use the apply button below. It opens the original posting for this job.",
            "full": "Read the full description on the original posting"}


def _description_html(raw_desc, apply_url, full_label="Read the full description on the original posting"):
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
                   f"{_html.escape(full_label)} &rarr;</a></p>")
    return "\n        ".join(out), words


# ── Take-home pay example (12 Dec 2026) ──────────────────────────────────────
# Arun spotted that the old hard-coded table did not add up (₹1,00,000 less its
# deductions is not ₹81,344) and overstated tax (₹12 LPA pays no income tax under
# the new regime). These figures are now worked out with the same rules as the
# site's salary calculator (tools_pages/tax_engine.js, tjInHand): basic 50% of
# CTC, employer PF and gratuity inside CTC, employee PF 12% of basic, new-regime
# slabs, ₹75,000 standard deduction, Section 87A rebate with marginal relief, 4% cess.

_NEW_SLABS = ((400000, 0.0), (800000, 0.05), (1200000, 0.10), (1600000, 0.15),
              (2000000, 0.20), (2400000, 0.25), (float("inf"), 0.30))
STD_DEDUCTION_NEW = 75000
PT_YEAR_EXAMPLE = 2500   # Karnataka, Maharashtra, Tamil Nadu are about ₹2,500 a year; some states charge none


def new_regime_tax(taxable):
    """Yearly income tax under the new regime (no surcharge below ₹50 lakh), cess included."""
    taxable = max(0.0, taxable)
    tax, lower = 0.0, 0.0
    for upto, rate in _NEW_SLABS:
        if taxable > lower:
            tax += (min(taxable, upto) - lower) * rate
        lower = upto
    if taxable <= 1200000:
        tax = 0.0
    else:
        tax = min(tax, taxable - 1200000)   # marginal relief just above ₹12 lakh
    return round(tax * 1.04)


VARIABLE_PCT_EXAMPLE = 0.10   # a common share of CTC paid as yearly variable / bonus


def take_home(ctc, basic_pct=0.50, pt_year=PT_YEAR_EXAMPLE, variable_pct=0.0):
    """Monthly figures for a CTC, the way tools_pages/tax_engine.js (tjInHand) works them out.

    Variable pay is paid once a year, so it is not in the monthly figures; income tax
    is shared between the monthly pay and the variable pay in proportion, as the
    calculator does. Rounded so the monthly rows add up exactly.
    """
    variable = ctc * variable_pct
    fixed = ctc - variable
    basic = fixed * basic_pct
    pf_y = basic * 0.12
    grat_y = basic * 15 / 26 / 12
    gross_y = fixed - pf_y - grat_y
    income = gross_y + variable
    tax_y = new_regime_tax(income - STD_DEDUCTION_NEW)
    employer_pf = round(pf_y / 12)
    gratuity = round(grat_y / 12)
    fixed_m = round(fixed / 12)
    gross_m = fixed_m - employer_pf - gratuity
    pt_m = round(pt_year / 12)
    tax_m = round(tax_y * (gross_y / income) / 12) if income else 0
    before_tax = gross_m - employer_pf - pt_m          # employee PF equals employer PF
    var_tax = round(tax_y * (variable / income)) if income and variable else 0
    return {"ctc": round(ctc / 12), "fixed": fixed_m, "employer_pf": employer_pf, "gratuity": gratuity,
            "gross": gross_m, "employee_pf": employer_pf, "pt": pt_m, "tax": tax_m,
            "before_tax": before_tax, "in_hand": before_tax - tax_m, "tax_year": tax_y,
            "variable_year": round(variable), "variable_after_tax": round(variable) - var_tax}


def _inr(n):
    """Indian digit grouping: 1,50,979."""
    s = str(int(round(abs(n))))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        head = ",".join([head[max(0, i - 2):i] for i in range(len(head), 0, -2)][::-1])
        s = head + "," + tail
    return "₹" + s


def _take_home_table(packages=(1200000, 2400000), variable_pct=VARIABLE_PCT_EXAMPLE):
    cols = [take_home(c) for c in packages]
    vcols = [take_home(c, variable_pct=variable_pct) for c in packages]
    vp = int(round(variable_pct * 100))
    td = 'style="padding: 11px 14px; text-align: right; white-space: nowrap;"'
    tdl = 'style="padding: 11px 14px;"'
    minus = 'style="padding: 11px 14px; text-align: right; white-space: nowrap; color: #b91c1c;"'
    sub = 'style="padding: 11px 14px; text-align: right; white-space: nowrap; font-weight: 800; color: #0f172a;"'
    note_css = 'style="font-size: 12.5px; color: #64748b; font-weight: 500;"'

    def row(label, key, kind="plain", note=""):
        lab = f'{label}<br><span {note_css}>{note}</span>' if note else label
        if kind == "minus":
            cells = "".join(f'<td {minus}>− {_inr(c[key])}</td>' for c in cols)
            return f'<tr style="border-bottom: 1px solid #e2e8f0;"><td {tdl}>{lab}</td>{cells}</tr>'
        if kind == "sub":
            cells = "".join(f'<td {sub}>{_inr(c[key])}</td>' for c in cols)
            return f'<tr style="border-bottom: 1px solid #cbd5e1; background: #f8fafc;"><td {tdl}><strong>{lab}</strong></td>{cells}</tr>'
        if kind == "total":
            cells = "".join(f'<td style="padding: 13px 14px; text-align: right; white-space: nowrap; font-weight: 900; color: #15803d; font-size: 17px;">{_inr(c[key])}</td>' for c in cols)
            return f'<tr style="background: #f0fdf4; border-top: 2px solid #16a34a;"><td {tdl}><strong style="color: #15803d;">{lab}</strong></td>{cells}</tr>'
        cells = "".join(f'<td {td}>{_inr(c[key])}</td>' for c in cols)
        return f'<tr style="border-bottom: 1px solid #e2e8f0;"><td {tdl}>{lab}</td>{cells}</tr>'

    heads = "".join(f'<th style="padding: 12px 14px; text-align: right;">₹{c // 100000} LPA</th>' for c in packages)
    rows = "".join([
        row("CTC per month", "ctc"),
        row("Employer PF", "employer_pf", "minus", "12% of basic. Part of CTC, goes to your PF account"),
        row("Gratuity set aside", "gratuity", "minus", "Part of CTC, paid when you leave after 5 years"),
        row("= Gross salary", "gross", "sub"),
        row("Your PF", "employee_pf", "minus", "12% of basic, saved in your PF account"),
        row("Professional tax", "pt", "minus", "About ₹2,500 a year in KA, MH, TN; nil in some states"),
        row("= Take-home without income tax", "before_tax", "sub"),
        row("Income tax (incl. 4% cess)", "tax", "minus", "₹0 up to ₹12 lakh taxable income (Section 87A)"),
        row("= Take-home with income tax", "in_hand", "total"),
    ])

    def bracket(c):
        if c["before_tax"] == c["in_hand"]:
            return f'<strong>{_inr(c["in_hand"])}</strong><br><span {note_css}>no income tax at this pay</span>'
        return (f'<strong>{_inr(c["in_hand"])}</strong> – {_inr(c["before_tax"])}<br>'
                f'<span {note_css}>with income tax – without income tax</span>')

    def variable_cell(c):
        line = f'{bracket(c)}<br><span {note_css}>plus {_inr(c["variable_year"])} variable pay once a year'
        if c["variable_after_tax"] != c["variable_year"]:
            line += f' ({_inr(c["variable_after_tax"])} after tax)'
        return line + "</span>"

    rcell = 'style="padding: 12px 14px; text-align: right; vertical-align: top;"'
    range_rows = (
        f'<tr style="border-bottom: 1px solid #e2e8f0;"><td {tdl}><strong>No variable pay</strong></td>'
        + "".join(f"<td {rcell}>{bracket(c)}</td>" for c in cols) + "</tr>"
        f'<tr><td {tdl}><strong>{vp}% of CTC as variable pay</strong><br><span {note_css}>Paid once a year, so the monthly pay is lower</span></td>'
        + "".join(f"<td {rcell}>{variable_cell(c)}</td>" for c in vcols) + "</tr>"
    )
    return f"""<p>Two common package sizes, worked out the same way as our salary calculator. This is an example, not this job's salary.</p>
    <div style="overflow-x: auto; margin: 20px 0;">
        <table class="google-anno-skip" data-google-anno-skip="true" style="width: 100%; border-collapse: collapse; text-align: left; font-size: 14.5px;">
            <thead><tr style="background: #1e293b; color: #ffffff;"><th style="padding: 12px 14px;">Per month, no variable pay</th>{heads}</tr></thead>
            <tbody>{rows}</tbody>
        </table>
    </div>
    <p style="margin: 22px 0 8px 0; font-weight: 700; color: #0f172a;">Take-home per month: the range</p>
    <div style="overflow-x: auto; margin: 0 0 20px 0;">
        <table class="google-anno-skip" data-google-anno-skip="true" style="width: 100%; border-collapse: collapse; text-align: left; font-size: 14.5px; border: 1px solid #e2e8f0;">
            <thead><tr style="background: #f1f5f9; color: #0f172a;"><th style="padding: 12px 14px;">If your offer has</th>{heads}</tr></thead>
            <tbody>{range_rows}</tbody>
        </table>
    </div>
    <p style="font-size: 13.5px; color: #475569;">Assumes basic pay is 50% of fixed pay and the new tax regime with the ₹75,000 standard deduction. "Without income tax" is your pay before income tax is taken. Your offer letter's split may differ, so the take-home will too.</p>"""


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
    t = apply_target(apply_url, company)
    description, desc_words = _description_html(raw_desc, apply_url, t["full"])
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
            {e(company)} is hiring a <strong>{e(role_name)}</strong> in <strong>{e(location)}</strong>. The role details below come from the employer's posting. {e(t["sentence"])}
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
            <div {_CELL}><span {_CELL_LABEL}>How to apply</span><br><strong {_CELL_VALUE}>{e(t["cell"])}</strong></div>
        </div>
    </div>

    <h2 id="section-description" {_H2}>2. Job description from {e(company)}</h2>
    <div class="tj360-job-description" style="margin: 16px 0 8px 0;">
        {description}
    </div>

    <h2 id="section-stack" {_H2}>3. Skills that usually matter in {e(d["name"])} roles</h2>
    <p>General guidance from TechJobs360 for {e(d["name"])} roles, not part of {e(company)}'s posting. The job description above is what counts for this role.</p>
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
    {_take_home_table()}
    <div class="tj360-tools-box google-anno-skip" data-google-anno-skip="true" style="background: linear-gradient(135deg, #eff6ff 0%, #dbeafe 100%); border: 2px solid #bfdbfe; border-radius: 16px; padding: 24px; text-align: center; margin: 28px 0;">
        <p style="margin: 0 0 14px 0; font-size: 15px; color: #1e293b; font-weight: 600;">Work out the take-home pay for your own offer, in either tax regime.</p>
        <a href="https://www.techjobs360.com/in-hand-salary-calculator/" style="background: #2563eb; color: #ffffff; padding: 12px 28px; font-size: 15px; font-weight: 700; border-radius: 10px; text-decoration: none; display: inline-block;">Open the salary calculator &rarr;</a>
    </div>

    <h2 id="section-faq" {_H2}>6. Questions and how to apply</h2>
    <div class="google-anno-skip" data-google-anno-skip="true" style="display: flex; flex-direction: column; gap: 18px; margin: 20px 0 36px 0;">
        <div><p style="font-size: 16.5px; font-weight: 700; color: #0f172a; margin: 0 0 6px 0;">How do I apply?</p><p {_CARD_TEXT}>{e(t["faq"])}</p></div>
        <div><p style="font-size: 16.5px; font-weight: 700; color: #0f172a; margin: 0 0 6px 0;">Does TechJobs360 recruit for this job or charge a fee?</p><p {_CARD_TEXT}>No. We list openings from employers' career sites. {e(company)} runs the hiring, and nobody should ask you to pay to apply.</p></div>
        <div><p style="font-size: 16.5px; font-weight: 700; color: #0f172a; margin: 0 0 6px 0;">Is this job still open?</p><p {_CARD_TEXT}>We re-check the apply link every day and take down jobs whose posting has closed.</p></div>
        <div><p style="font-size: 16.5px; font-weight: 700; color: #0f172a; margin: 0 0 6px 0;">Should I apply if I don't match every requirement?</p><p {_CARD_TEXT}>Usually yes, if you meet most of the core requirements and can show you learn quickly. A referral from someone on the team can help your resume get read.</p></div>
    </div>

    <div class="tj-apply google-anno-skip" data-google-anno-skip="true" style="text-align: center; margin: 40px 0 20px 0; background: #ffffff; border: 2px solid #e2e8f0; border-radius: 16px; padding: 32px;">
        <p style="margin: 0 0 16px 0; font-size: 20px; font-weight: 800; color: #0f172a;">Apply for {e(role_name)} at {e(company)}</p>
        <a href="{e(apply_url, quote=True)}" target="_blank" rel="noopener nofollow" style="background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%); color: #ffffff !important; padding: 16px 42px; border-radius: 12px; font-weight: 800; font-size: 17px; text-decoration: none; display: inline-block;">{e(t["button"])} &rarr;</a>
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
