"""Install or switch off the "TJ360 - salary tools print sheet" snippet.

Built from snippets/calc_print.src.php and tools_pages/print.js. Rolled out one tool page
at a time (Arun, 16 Dec 2026):

    python calc_print.py install in-hand-salary-calculator,gratuity-calculator
    python calc_print.py off
"""
import os
import re
import sys

from site_ops import _req, log, purge_cache

NAME = "TJ360 - salary tools print sheet"
HERE = os.path.dirname(os.path.abspath(__file__))


class _Args:
    dry_run = False


def code(live):
    if not re.fullmatch(r"[a-z0-9,-]*", live):
        raise SystemExit("page list: slugs separated by commas")
    js = open(os.path.join(HERE, "tools_pages", "print.js"), encoding="utf-8").read().rstrip()
    if re.search(r"^\s*(JS|CSS)\b", js, re.M):
        raise SystemExit("print.js contains a heredoc end marker")
    src = open(os.path.join(HERE, "snippets", "calc_print.src.php"), encoding="utf-8").read()
    src = src.replace("__PRINT_JS__", js)
    src = src.replace("define( 'TJ360_PRINT_LIVE', '' );", f"define( 'TJ360_PRINT_LIVE', '{live}' );")
    return src[len("<?php"):].lstrip("\n") if src.startswith("<?php") else src


def _existing():
    snippets, _ = _req("GET", "/code-snippets/v1/snippets")
    return next((x for x in snippets if (x.get("name") or "") == NAME), None)


def install(live):
    ex = _existing()
    body = {"name": NAME, "code": code(live), "scope": "front-end", "active": True,
            "desc": f"Save as PDF, Print and Copy link on: {live}. Undo: deactivate."}
    saved, _ = _req("POST", f"/code-snippets/v1/snippets/{ex['id']}" if ex else "/code-snippets/v1/snippets", body)
    if not saved.get("active"):
        saved, _ = _req("POST", f"/code-snippets/v1/snippets/{saved.get('id')}", {"active": True})
    log(f"Snippet #{saved.get('id')} '{NAME}' saved for {live}: active={saved.get('active')}")
    if not saved.get("active"):
        print("::error::print snippet is not active (Code Snippets deactivates code that errors)")
        raise SystemExit(1)
    purge_cache(_Args())


def off():
    ex = _existing()
    if ex:
        _req("POST", f"/code-snippets/v1/snippets/{ex['id']}", {"active": False})
        purge_cache(_Args())
    log(f"Print snippet: {'switched off' if ex else 'not installed'}.")


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "off":
        off()
    elif len(sys.argv) >= 3 and sys.argv[1] == "install":
        install(sys.argv[2])
    elif len(sys.argv) >= 3 and sys.argv[1] == "build":
        open(sys.argv[3] if len(sys.argv) > 3 else "/tmp/calc_print.php", "w", encoding="utf-8").write("<?php\n" + code(sys.argv[2]))
    else:
        raise SystemExit(__doc__)
