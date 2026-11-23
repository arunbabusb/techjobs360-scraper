"""Read-only: scripts, stylesheets and fonts a page loads (as a phone), printed as notices."""
import re
import sys
import urllib.request

UA = "Mozilla/5.0 (Linux; Android 11; moto g power (2022)) AppleWebKit/537.36 Chrome/128 Mobile Safari/537.36"
for url in sys.argv[1:] or ["https://www.techjobs360.com/", "https://www.techjobs360.com/jobs/"]:
    html = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60).read().decode("utf-8", "replace")
    srcs = re.findall(r"<script\b([^>]*)>", html)
    ext = [re.sub(r"\s+", " ", a)[:170] for a in srcs if "src=" in a]
    inline = [m[:140].replace("\n", " ") for m in re.findall(r"<script\b(?![^>]*src=)[^>]*>(.*?)</script>", html, re.S) if m.strip()]
    css = [re.sub(r"\s+", " ", m)[:160] for m in re.findall(r"<link\b[^>]*stylesheet[^>]*>", html)]
    print(f"::notice title=scripts {url}::{len(ext)} external: " + " || ".join(ext)[:3800])
    print(f"::notice title=inline {url}::{len(inline)} inline: " + " || ".join(inline)[:3800])
    print(f"::notice title=css {url}::{len(css)} css: " + " || ".join(css)[:3800])
    print(f"::notice title=size {url}::{len(html)} bytes html; google fonts: {html.count('fonts.googleapis')}; "
          f"adsbygoogle: {html.count('adsbygoogle')}; ins: {html.count('<ins')}")
