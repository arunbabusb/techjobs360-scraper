"""Temporary read-only look at career guide posts."""
import re

import requests

from job_quality import UA, WP

rows = requests.get(WP + "/wp-json/wp/v2/posts?per_page=100&categories=245&_fields=id,date,slug,title,content,link,status&orderby=date&order=desc",
                    headers=UA, timeout=90).json()
for r in rows:
    c = r["content"]["rendered"]
    print("AUDIT|", r["id"], r["date"], r["slug"], r["title"]["rendered"][:60], "len", len(c), "h2", c.count("<h2"),
          "tbl", c.count("<table"), "style", "<style" in c, "key", "tj-key" in c)
