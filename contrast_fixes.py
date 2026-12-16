"""Install, step up or switch off the "TJ360 - contrast fixes" snippet (snippets/contrast_fixes.php).

Arun, 15 Dec 2026: "some colors are not visible in light". Six places fell below the
WCAG AA contrast ratio; the snippet fixes them in stages 1-6, rolled out one at a time
with the site checked after each (contrast_check.py).

    python contrast_fixes.py install 3   # stages 1..3 live
    python contrast_fixes.py off         # undo: switch the snippet off
"""
import os
import re
import sys

from site_ops import _req, log, purge_cache

NAME = "TJ360 - contrast fixes"


class _Args:
    dry_run = False


def _code(stage):
    code = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "snippets", "contrast_fixes.php"),
                encoding="utf-8").read()
    if code.startswith("<?php"):
        code = code[len("<?php"):].lstrip("\n")
    new, n = re.subn(r"if \( ! defined\( 'TJ360_CONTRAST_STAGE' \) \) \{ define\( 'TJ360_CONTRAST_STAGE', 0 \); \}",
                     f"if ( ! defined( 'TJ360_CONTRAST_STAGE' ) ) {{ define( 'TJ360_CONTRAST_STAGE', {int(stage)} ); }}", code)
    if n != 1:
        raise SystemExit("stage line not found in snippets/contrast_fixes.php")
    return new


def _existing():
    snippets, _ = _req("GET", "/code-snippets/v1/snippets")
    return next((x for x in snippets if (x.get("name") or "") == NAME), None)


def install(stage):
    stage = int(stage)
    if not 1 <= stage <= 13:
        raise SystemExit("stage must be 1-13")
    ex = _existing()
    body = {"name": NAME, "code": _code(stage), "scope": "front-end", "active": True,
            "desc": f"Readable colours on white pages (WCAG AA), stages 1-{stage} of 13. Undo: deactivate."}
    saved, _ = _req("POST", f"/code-snippets/v1/snippets/{ex['id']}" if ex else "/code-snippets/v1/snippets", body)
    if not saved.get("active"):
        saved, _ = _req("POST", f"/code-snippets/v1/snippets/{saved.get('id')}", {"active": True})
    log(f"Snippet #{saved.get('id')} '{NAME}' saved at stage {stage}: active={saved.get('active')}")
    if not saved.get("active"):
        print("::error::contrast snippet is not active (Code Snippets deactivates code that errors)")
        raise SystemExit(1)
    purge_cache(_Args())


def off():
    ex = _existing()
    if ex:
        _req("POST", f"/code-snippets/v1/snippets/{ex['id']}", {"active": False})
        purge_cache(_Args())
    log(f"Contrast snippet: {'switched off' if ex else 'not installed'}.")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "install":
        install(sys.argv[2] if len(sys.argv) > 2 else 0)
    elif cmd == "off":
        off()
    else:
        raise SystemExit(__doc__)
