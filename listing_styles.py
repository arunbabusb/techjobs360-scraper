"""
Inline the job-body CSS, because WP Job Manager strips <style> and leaves the text.

THE BUG THIS FIXES
------------------
generate_rich_seo_job_content() opens the body with a <style> block scoped to
.tj360-job. That is fine for a plain post, but WP Job Manager renders a
job_listing description through wp_kses_post(), which allows no <style> element.
kses removes the tags and keeps their text content, so every listing published
this way opened with three hundred words of raw CSS as visible body copy:

    .tj360-job{--tj-ink:#0f172a;--tj-body:#334155; ... }
    .tj360-job h2{font-size:24px;font-weight:800; ... }

kses does permit a style attribute on ordinary elements, so the same design
survives if it is carried per-element instead of in a stylesheet.

WHAT IS AND IS NOT CARRIED OVER
-------------------------------
Custom properties (--tj-ink and friends) do not survive safecss_filter_attr, so
every value here is a literal. Descendant rules like `.tj-fact dt` become styles
on the dt itself.

Typographic rules for bare h2/h3/p/li inside the body are deliberately dropped
rather than inlined: the theme already styles those sensibly, and inlining them
would fight it on every listing. What is kept is the component styling the
markup genuinely needs — the facts grid, the skills pills, the apply box, the
source panel — which looks broken without it.
"""

import re

# class -> inline style. Literal colours only: CSS custom properties are stripped
# by safecss_filter_attr, so a var() reference would resolve to nothing.
CLASS_STYLES = {
    "tj360-job":
        "color:#334155;line-height:1.75;font-size:16.5px;max-width:72ch;"
        "font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif",
    "tj360-byline":
        "font-size:13.5px;color:#64748b;border-bottom:1px solid #e2e8f0;"
        "padding-bottom:14px;margin-bottom:22px",
    "tj-facts":
        "display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:1px;"
        "background:#e2e8f0;border:1px solid #e2e8f0;border-radius:10px;"
        "overflow:hidden;margin:0 0 26px",
    "tj-fact":
        "background:#fff;padding:14px 16px",
    "tj-source":
        "background:#f8fafc;border-left:3px solid #1d4ed8;border-radius:0 8px 8px 0;"
        "padding:18px 22px;margin:0 0 24px",
    "tj-skills":
        "display:flex;flex-wrap:wrap;gap:8px;margin:0 0 22px;padding:0;list-style:none",
    "tj-apply":
        "border:2px solid #1d4ed8;border-radius:12px;padding:24px;text-align:center;margin:30px 0",
    "tj-btn":
        "background:#1d4ed8;color:#fff;padding:14px 34px;border-radius:8px;font-weight:700;"
        "font-size:16px;text-decoration:none;display:inline-block",
    "tj-note":
        "font-size:13px;color:#64748b;margin:12px 0 0",
    "tj-general":
        "background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;padding:20px 24px;margin:28px 0",
    "tj-tag":
        "display:inline-block;font-size:11.5px;letter-spacing:.07em;text-transform:uppercase;"
        "color:#64748b;font-weight:700;margin-bottom:8px",
    "tj-disclaimer":
        "font-size:13px;color:#64748b;border-top:1px solid #e2e8f0;padding-top:16px;margin-top:30px",
}

# Descendant rules, applied to bare tags that only ever appear inside one of the
# components above.
DESCENDANT_STYLES = {
    ("tj-fact", "dt"):
        "font-size:11.5px;letter-spacing:.07em;text-transform:uppercase;"
        "color:#64748b;font-weight:700;margin-bottom:5px",
    ("tj-fact", "dd"):
        "margin:0;font-size:15.5px;font-weight:600;color:#0f172a",
    ("tj-skills", "li"):
        "background:#eef2ff;color:#3730a3;border:1px solid #c7d2fe;border-radius:20px;"
        "padding:5px 13px;font-size:14px;font-weight:600;margin:0",
}

STYLE_BLOCK = re.compile(r"<style\b[^>]*>.*?</style>", re.DOTALL | re.IGNORECASE)

# CSS that already leaked into a published body as plain text. Matches from the
# first rule to the last closing brace of the block, anchored on the selector
# prefix so it cannot eat real copy.
LEAKED_CSS = re.compile(
    r"\s*\.tj(?:360)?-[\w-]*\s*\{.*?\}\s*(?=<|\Z)", re.DOTALL)


def _add_style(tag_html, style):
    """Merge a style declaration into one tag, keeping any style already there."""
    existing = re.search(r'\sstyle="([^"]*)"', tag_html)
    if existing:
        merged = f"{style};{existing.group(1)}".strip(";")
        return tag_html.replace(existing.group(0), f' style="{merged}"')
    return tag_html[:-1].rstrip() + f' style="{style}">'


def inline(html):
    """Return the body with its stylesheet removed and its design carried inline."""
    if not html:
        return html

    html = STYLE_BLOCK.sub("", html)
    # A body published before this fix carries the CSS as text, not as a tag.
    html = LEAKED_CSS.sub("", html)

    for cls, style in CLASS_STYLES.items():
        pattern = re.compile(
            r'<(\w+)([^>]*\bclass="[^"]*\b' + re.escape(cls) + r'\b[^"]*"[^>]*)>')
        html = pattern.sub(lambda m: _add_style(m.group(0), style), html)

    for (parent_cls, tag), style in DESCENDANT_STYLES.items():
        # Only inside that parent's own block, so a dt elsewhere is untouched.
        block = re.compile(
            r'(<(\w+)[^>]*\bclass="[^"]*\b' + re.escape(parent_cls) + r'\b[^"]*"[^>]*>)(.*?)(</\2>)',
            re.DOTALL)

        def restyle(m, tag=tag, style=style):
            inner = re.sub(
                r"<" + tag + r"(\s[^>]*)?>",
                lambda t: _add_style(t.group(0), style),
                m.group(3))
            return m.group(1) + inner + m.group(4)

        html = block.sub(restyle, html)

    return html.strip()


def needs_fix(html):
    """True when a stored body still carries a stylesheet or leaked CSS text."""
    return bool(html) and (
        "<style" in html.lower() or bool(re.search(r"\.tj(?:360)?-[\w-]*\s*\{", html)))
