import urllib.request
import sys

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

try:
    req = urllib.request.Request("https://www.techjobs360.com/wp-content/mu-plugins/tj360-styles.css", headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req) as res:
        print(res.read().decode("utf-8", errors="ignore")[:2000])
except Exception as e:
    print("Error:", e)
