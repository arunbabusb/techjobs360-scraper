"""
Inline the job-body typography, because WP Job Manager strips <style>.

THE ORIGINAL BUG
----------------
generate_rich_seo_job_content() opens the body with a <style> block scoped to
.tj360-job. WP Job Manager renders a job_listing description through
wp_kses_post(), which permits no <style> element: kses removes the tags and
keeps their text content, so listings opened with 300 words of raw CSS as
visible copy. kses does allow a style attribute on ordinary elements, so the
design is carried per-element here instead.

THE TYPE SYSTEM
---------------
An earlier version of this module dropped the rules for bare h2/h3/p/li on the
theory that the theme would style them. It does not, usefully: JobScout sets
.entry-content to #555 at line-height 1.6 and leaves headings on an em-based
scale relative to whatever the container inherits, so a 3000-word job body came
out as one undifferentiated slab. Every text element is therefore styled here.

Choices, and why:

  Face      'Nunito Sans' — the theme's own --primary-font, already self-hosted,
            so headings and body match the chrome around them instead of
            fighting it. No new font is loaded. The fallbacks are only for the
            moment before the face resolves.

  Scale     A 1.25 ratio off a 17px base: 17 / 21 / 26 / 33. Bigger than the
            theme's 16px normal because a job description is read, not scanned,
            and the measure is capped so the longer line does not sprawl.

  Measure   66ch. .entry-content is already 80% of the column, which on a wide
            screen is far past the 60-75 characters a reader tracks comfortably.

  Rhythm    Space above a heading is roughly three times the space below it, so
            a heading binds to the text it introduces rather than floating
            between two blocks. Values are absolute, since margin collapsing
            through inline styles is unreliable across kses-filtered markup.

  Colour    #1f2937 body on white — darker than the theme's #555, which is under
            4.5:1 at this size. Headings go to #0f172a for hierarchy without
            introducing a second hue.

Custom properties do not survive safecss_filter_attr, so every value is literal.
"""

import re

STYLE_VERSION = "2"

FONT = ("'Nunito Sans',-apple-system,BlinkMacSystemFont,'Segoe UI',"
        "Roboto,Helvetica,Arial,sans-serif")

INK = "#0f172a"       # headings
BODY = "#1f2937"      # running text
MUTED = "#5b6672"     # labels, captions, disclaimers
LINE = "#e2e8f0"
ACCENT = "#1d4ed8"
PANEL = "#f8fafc"

# Bare tags inside the job body. Applied last so a component class below wins
# where the two overlap.
TAG_STYLES = {
    "h2": (f"font-family:{FONT};font-size:26px;font-weight:800;color:{INK};"
           "line-height:1.3;letter-spacing:-.015em;margin:44px 0 14px"),
    "h3": (f"font-family:{FONT};font-size:21px;font-weight:700;color:{INK};"
           "line-height:1.35;letter-spacing:-.01em;margin:32px 0 10px"),
    "h4": (f"font-family:{FONT};font-size:17.5px;font-weight:700;color:{INK};"
           "line-height:1.4;margin:26px 0 8px"),
    "p": (f"font-family:{FONT};font-size:17px;line-height:1.7;color:{BODY};"
          "margin:0 0 18px"),
    "ul": "margin:0 0 20px;padding-left:24px",
    "ol": "margin:0 0 20px;padding-left:24px",
    "li": (f"font-family:{FONT};font-size:17px;line-height:1.7;color:{BODY};"
           "margin:0 0 9px"),
    "strong": f"font-weight:700;color:{INK}",
    "a": f"color:{ACCENT};text-decoration:underline",
    "table": "width:100%;border-collapse:collapse;margin:0 0 22px;font-size:16px",
    "th": (f"font-family:{FONT};text-align:left;font-size:12px;font-weight:700;"
           f"letter-spacing:.06em;text-transform:uppercase;color:{MUTED};"
           f"border-bottom:1px solid {LINE};padding:10px 12px"),
    "td": (f"font-family:{FONT};font-size:16px;color:{BODY};"
           f"border-bottom:1px solid {LINE};padding:10px 12px"),
}

# Component classes. Applied before the tag pass so these win on shared elements.
CLASS_STYLES = {
    "tj360-job":
        f"font-family:{FONT};color:{BODY};line-height:1.7;font-size:17px;"
        "max-width:66ch;margin:0 auto",
    "tj360-byline":
        f"font-family:{FONT};font-size:14px;line-height:1.6;color:{MUTED};"
        f"border-bottom:1px solid {LINE};padding-bottom:16px;margin:0 0 28px",
    "tj-facts":
        "display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));"
        f"gap:1px;background:{LINE};border:1px solid {LINE};border-radius:12px;"
        "overflow:hidden;margin:0 0 30px",
    "tj-fact":
        "background:#fff;padding:16px 18px",
    "tj-source":
        f"background:{PANEL};border-left:3px solid {ACCENT};"
        "border-radius:0 10px 10px 0;padding:20px 24px;margin:0 0 28px",
    "tj-skills":
        "display:flex;flex-wrap:wrap;gap:8px;margin:0 0 26px;padding:0;list-style:none",
    "tj-apply":
        f"border:2px solid {ACCENT};border-radius:14px;padding:28px 24px;"
        "text-align:center;margin:36px 0",
    "tj-btn":
        f"background:{ACCENT};color:#fff;padding:15px 36px;border-radius:9px;"
        f"font-family:{FONT};font-weight:800;font-size:16.5px;letter-spacing:.01em;"
        "text-decoration:none;display:inline-block",
    "tj-note":
        f"font-family:{FONT};font-size:13.5px;line-height:1.55;color:{MUTED};margin:14px 0 0",
    "tj-general":
        f"background:{PANEL};border:1px solid {LINE};border-radius:12px;"
        "padding:22px 26px;margin:32px 0",
    "tj-tag":
        f"font-family:{FONT};display:inline-block;font-size:11.5px;letter-spacing:.08em;"
        f"text-transform:uppercase;color:{MUTED};font-weight:800;margin:0 0 10px",
    "tj-disclaimer":
        f"font-family:{FONT};font-size:13.5px;line-height:1.6;color:{MUTED};"
        f"border-top:1px solid {LINE};padding-top:18px;margin:36px 0 0",
}

# Descendant rules, scoped to their parent's block. The apply button is not here:
# it carries .tj-btn, which CLASS_STYLES already covers, and listing it twice
# emitted the whole declaration block twice into every listing's markup.
DESCENDANT_STYLES = {
    ("tj-fact", "dt"):
        f"font-family:{FONT};font-size:11.5px;letter-spacing:.08em;"
        f"text-transform:uppercase;color:{MUTED};font-weight:800;margin:0 0 6px",
    ("tj-fact", "dd"):
        f"font-family:{FONT};margin:0;font-size:16px;line-height:1.45;"
        f"font-weight:700;color:{INK}",
    ("tj-skills", "li"):
        f"font-family:{FONT};background:#eef2ff;color:#3730a3;border:1px solid #c7d2fe;"
        "border-radius:20px;padding:6px 14px;font-size:14px;font-weight:700;margin:0",
}

STYLE_BLOCK = re.compile(r"<style\b[^>]*>.*?</style>", re.DOTALL | re.IGNORECASE)

# CSS that already leaked into a published body as plain text. Anchored on the
# selector prefix so it cannot eat real copy.
LEAKED_CSS = re.compile(r"\s*\.tj(?:360)?-[\w-]*\s*\{.*?\}\s*(?=<|\Z)", re.DOTALL)

STYLE_ATTR = re.compile(r'\s+style="[^"]*"')
MARKER = re.compile(r'\s+data-tj-style="(\d+)"')


def _add_style(tag_html, style):
    """Merge a declaration into one tag. Anything already present wins."""
    existing = re.search(r'\sstyle="([^"]*)"', tag_html)
    if existing:
        merged = f"{style};{existing.group(1)}".strip(";")
        return tag_html.replace(existing.group(0), f' style="{merged}"')
    return tag_html[:-1].rstrip() + f' style="{style}">'


def inline(html):
    """Return the body with its stylesheet removed and its type carried inline."""
    if not html:
        return html

    html = STYLE_BLOCK.sub("", html)
    html = LEAKED_CSS.sub("", html)

    # Drop styles from a previous pass so re-running restyles rather than
    # layering a stale declaration under the new one. Every style attribute in
    # this body was written by this module, so clearing them all is safe.
    html = STYLE_ATTR.sub("", html)
    html = MARKER.sub("", html)

    # Components first: _add_style lets an existing declaration win, so applying
    # these before the tag pass is what makes a class beat a bare tag.
    for cls, style in CLASS_STYLES.items():
        pattern = re.compile(
            r'<(\w+)([^>]*\bclass="[^"]*\b' + re.escape(cls) + r'\b[^"]*"[^>]*)>')
        html = pattern.sub(lambda m: _add_style(m.group(0), style), html)

    for (parent_cls, tag), style in DESCENDANT_STYLES.items():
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

    for tag, style in TAG_STYLES.items():
        html = re.sub(
            r"<" + tag + r"(\s[^>]*)?>",
            lambda m: _add_style(m.group(0), style),
            html)

    # Stamp the version so a later change to this module can find and restyle
    # bodies written by an earlier one.
    html = html.replace('<div class="tj360-job', f'<div data-tj-style="{STYLE_VERSION}" class="tj360-job', 1)
    return html.strip()


def needs_fix(html):
    """True when a stored body needs styling, or was styled by an older pass."""
    if not html:
        return False
    if "<style" in html.lower() or re.search(r"\.tj(?:360)?-[\w-]*\s*\{", html):
        return True
    stamped = MARKER.search(html)
    return not stamped or stamped.group(1) != STYLE_VERSION
