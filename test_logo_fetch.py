import io
import urllib.request
from PIL import Image

domains = [
    ("Pure Storage", "purestorage.com"),
    ("Rubrik", "rubrik.com"),
    ("Datadog", "datadoghq.com"),
    ("InMobi", "inmobi.com"),
    ("Stripe", "stripe.com"),
    ("Okta", "okta.com"),
    ("Coinbase", "coinbase.com"),
]

for name, domain in domains:
    urls = [
        f"https://unavatar.io/{domain}",
        f"https://www.google.com/s2/favicons?domain={domain}&sz=256",
        f"https://logo.clearbit.com/{domain}"
    ]
    found = False
    for u in urls:
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=5) as resp:
                data = resp.read()
                img = Image.open(io.BytesIO(data))
                print(f"[OK] {name} ({domain}) -> {u} : {img.size} {img.format} {img.mode}")
                found = True
                break
        except Exception as e:
            continue
    if not found:
        print(f"[FAIL] {name} ({domain}) could not fetch logo")
