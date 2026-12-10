"""Temporary read-only check of the Off-Campus page."""
import re, time, html, requests
from job_quality import UA, WP
r = requests.get(f"{WP}/category/off-campus-drives-2026/?v={int(time.time())}", headers=UA, timeout=90)
print("OC|HTTP", r.status_code, "count", re.findall(r'tj360c-count">([\d,]+)', r.text))
for t, rest in re.findall(r'<h2 class="tj360c-title"><a [^>]*>(.*?)</a></h2>(.{0,600}?)</article>', r.text, re.S)[:30]:
    m = re.findall(r"<strong>(.*?)</strong>|(\d+ (?:m|h|d|w) ago)", rest)
    print("OC|", html.unescape(t)[:60], "|", " ".join(a or b for a, b in m))
