"""Install or switch off the "TJ360 - CV builder clean print" snippet (Arun, 16 Dec 2026).

    python cv_print.py install preview   # only on /cv-builder/?cvnew=1, for Arun to try
    python cv_print.py install live      # for everyone
    python cv_print.py off
"""
import os
import sys

from site_ops import _req, log, purge_cache

NAME = "TJ360 - CV builder clean print"
HERE = os.path.dirname(os.path.abspath(__file__))


class _Args:
    dry_run = False


def code(mode):
    if mode not in ("preview", "live"):
        raise SystemExit("mode: preview or live")
    src = open(os.path.join(HERE, "snippets", "cv_print.src.php"), encoding="utf-8").read()
    src = src.replace("define( 'TJ360_CV_MODE', 'preview' );", f"define( 'TJ360_CV_MODE', '{mode}' );")
    return src[len("<?php"):].lstrip("\n")


def _existing():
    snippets, _ = _req("GET", "/code-snippets/v1/snippets")
    return next((x for x in snippets if (x.get("name") or "") == NAME), None)


def install(mode):
    ex = _existing()
    body = {"name": NAME, "code": code(mode), "scope": "front-end", "active": True,
            "desc": f"CV builder: preview below the form, clean A4 print ({mode}). Undo: deactivate."}
    saved, _ = _req("POST", f"/code-snippets/v1/snippets/{ex['id']}" if ex else "/code-snippets/v1/snippets", body)
    if not saved.get("active"):
        saved, _ = _req("POST", f"/code-snippets/v1/snippets/{saved.get('id')}", {"active": True})
    log(f"Snippet #{saved.get('id')} '{NAME}' saved ({mode}): active={saved.get('active')}")
    if not saved.get("active"):
        print("::error::CV snippet is not active (Code Snippets deactivates code that errors)")
        raise SystemExit(1)
    purge_cache(_Args())


def off():
    ex = _existing()
    if ex:
        _req("POST", f"/code-snippets/v1/snippets/{ex['id']}", {"active": False})
        purge_cache(_Args())
    log(f"CV snippet: {'switched off' if ex else 'not installed'}.")


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "off":
        off()
    elif len(sys.argv) >= 3 and sys.argv[1] == "install":
        install(sys.argv[2])
    elif len(sys.argv) >= 3 and sys.argv[1] == "build":
        open(sys.argv[3] if len(sys.argv) > 3 else "/tmp/cv_print.php", "w", encoding="utf-8").write("<?php\n" + code(sys.argv[2]))
    else:
        raise SystemExit(__doc__)
