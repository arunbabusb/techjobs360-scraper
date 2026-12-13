"""Temporary read-only look at a few pages."""
import re
import time

import requests

from job_quality import UA, WP

for path in ("/job-category/engineering-management/", "/job-category/product-management-product-design-2/",
             "/category/tcs-jobs/", "/category/cognizant-jobs/", "/category/frontend-developer/"):
    r = requests.get(WP + path + f"?v={int(time.time())}", headers=UA, timeout=90, allow_redirects=False)
    print(f"AUDIT|{path}|{r.status_code}|{r.headers.get('location')}|len={len(r.text)}")
    t = re.sub(r"\s+", " ", re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", r.text, flags=re.S))
    print("AUDIT|TEXT|" + t[200:900])
    print("AUDIT|JOBS|", len(re.findall(r'/job/', r.text)), re.findall(r'tj360c-count[^>]*>[^<]*', r.text)[:2], re.findall(r'(\d+ (?:m|h|d|w) ago)', r.text)[:3])
