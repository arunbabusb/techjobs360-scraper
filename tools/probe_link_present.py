"""Read-only: does each page contain a given text? Usage: probe_link_present.py NEEDLE URL..."""
import sys
import urllib.request

UA = "Mozilla/5.0 (X11; Linux x86_64) Chrome/128 Safari/537.36"
needle, urls = sys.argv[1], sys.argv[2:]
for u in urls:
    try:
        h = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=60).read().decode("utf-8", "replace")
        i = h.find(needle)
        ctx = h[max(0, i - 160):i + 60].replace("\n", " ") if i >= 0 else ""
        print(f"::notice title={h.count(needle)}x {u}::{ctx}")
    except Exception as e:  # noqa: BLE001
        print(f"::notice title=error {u}::{e}")
