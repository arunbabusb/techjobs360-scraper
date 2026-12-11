"""Build the TechJobs360 tool pages: inline the shared CSS and tax engine. Output: tools_pages/out/<slug>.html"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = [
    ("in-hand-salary-calculator", "In-hand salary"),
    ("tech-salary-calculator", "Salary hike"),
    ("remote-income-calculator", "Remote USD income"),
    ("notice-period-calculator", "Notice period & buyout"),
    ("gratuity-calculator", "Gratuity"),
    ("job-offer-comparison-calculator", "Job offer comparison"),
    ("hourly-salary-converter", "Hourly to salary"),
    ("cv-builder", "ATS CV builder"),
]
PAGES = [t[0] for t in TOOLS if t[0] != "cv-builder"]


def build():
    css = re.sub(r"\s*\n\s*", "", open(os.path.join(HERE, "common.css"), encoding="utf-8").read())
    engine = open(os.path.join(HERE, "tax_engine.js"), encoding="utf-8").read()
    engine = engine.replace("if (typeof module !== 'undefined') module.exports = { TJTax: TJTax, tjInHand: tjInHand };", "")
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    out = {}
    for slug in PAGES:
        links = " · ".join(f'<a href="/{s}/">{n}</a>' for s, n in TOOLS if s != slug)
        body = open(os.path.join(HERE, f"{slug}.html"), encoding="utf-8").read()
        body = body.replace("{{CSS}}", css).replace("{{ENGINE}}", engine).replace("{{TOOLS_LINKS}}", links)
        body = body.replace('<div class="tjc" id=', '<div class="tjc google-anno-skip" data-google-anno-skip="true" id=', 1)
        # No blank lines: WordPress would split the HTML block at them.
        body = re.sub(r"\n\s*\n", "\n", body).strip()
        html = "<!-- wp:html -->\n" + body + "\n<!-- /wp:html -->"
        with open(os.path.join(HERE, "out", f"{slug}.html"), "w", encoding="utf-8") as f:
            f.write(html)
        out[slug] = html
    return out


if __name__ == "__main__":
    for k, v in build().items():
        print(k, len(v))
