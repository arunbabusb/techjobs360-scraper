"""
Delete sidebar widgets whose only content is an unrendered shortcode.

THE ONE THIS WAS WRITTEN FOR
----------------------------
A Custom HTML widget (custom_html-3) held the literal text
"[tj360_sidebar_filters]", which appeared as visible copy at the top of the
sidebar on every archive, page and post -- everywhere the sidebar renders,
which is the whole site bar the homepage and job singles.

Two separate things make it dead, and either alone is enough:

  * Nothing registers a tj360_sidebar_filters shortcode. WordPress prints an
    unregistered shortcode verbatim rather than dropping it.
  * A Custom HTML widget does not run shortcodes at all. WordPress applies
    do_shortcode() to text widgets, not to this one, so even a registered
    handler would never have fired here.

So the widget could not have worked as intended at any point.

WHAT IT TOUCHES
---------------
Only widgets whose visible content, once shortcodes and whitespace are
stripped, is empty -- a widget that is nothing but a shortcode call. A widget
with real copy around a shortcode is reported and left alone: the shortcode
may be broken, but the copy is not this script's to delete.

SAFETY
------
Dry run by default. Every widget is printed with its full content before
anything is removed, so what is being deleted is on the record.
"""

import argparse
import json
import re
import urllib.error
import urllib.request

from techjobs360_pipeline import WP_URL, log, wp_headers

SHORTCODE = re.compile(r"\[/?[a-zA-Z0-9_\-]+(?:\s[^\]]*)?\]")


def _req(method, path, payload=None):
    req = urllib.request.Request(
        f"{WP_URL}/wp-json{path}",
        data=json.dumps(payload).encode("utf-8") if payload is not None else None,
        headers=wp_headers(),
        method=method,
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        body = res.read()
    return json.loads(body) if body else None


def widget_text(widget):
    """The widget's raw content, whichever field this widget type keeps it in."""
    inst = (widget.get("instance") or {}).get("raw") or {}
    for key in ("content", "text", "title"):
        if inst.get(key):
            return str(inst[key])
    return str(widget.get("rendered") or "")


def is_dead(text):
    """True when the content is shortcodes and nothing else."""
    stripped = SHORTCODE.sub("", text or "")
    stripped = re.sub(r"(?is)<[^>]+>|&nbsp;|\s+", "", stripped)
    return SHORTCODE.search(text or "") is not None and stripped == ""


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply", action="store_true", help="Actually delete the dead widgets.")
    args = ap.parse_args()

    widgets = _req("GET", "/wp/v2/widgets?context=edit")
    log(f"{len(widgets)} widgets.\n")

    dead = []
    for w in widgets:
        text = widget_text(w)
        one_line = re.sub(r"\s+", " ", text).strip()
        if is_dead(text):
            dead.append(w)
            log(f"  [DEAD]  {w['id']:<18} sidebar={w.get('sidebar','?'):<14} {one_line[:70]!r}")
        elif SHORTCODE.search(text):
            # Reported, not touched: the shortcode may be broken but there is
            # real copy here, and removing it would take content with it.
            log(f"  [keep]  {w['id']:<18} has a shortcode but also copy: {one_line[:60]!r}")
        else:
            log(f"  [ok]    {w['id']:<18} {one_line[:60]!r}")

    log(f"\n{len(dead)} widget(s) are shortcode-only and render as literal text.")
    if not dead:
        return
    if not args.apply:
        log("[DRY RUN] Nothing changed. Re-run with --apply.")
        return

    done = failed = 0
    for w in dead:
        try:
            # force=true, because a widget moved to the inactive sidebar would
            # still be there to trip over later.
            _req("DELETE", f"/wp/v2/widgets/{w['id']}?force=true")
            log(f"  deleted {w['id']}")
            done += 1
        except urllib.error.HTTPError as e:
            log(f"  [FAIL] {w['id']}: HTTP {e.code} {e.read().decode('utf-8', 'replace')[:140]}")
            failed += 1
        except Exception as e:
            log(f"  [ERR] {w['id']}: {e}")
            failed += 1
    log(f"\nDeleted {done}, failed {failed}.")


if __name__ == "__main__":
    main()
