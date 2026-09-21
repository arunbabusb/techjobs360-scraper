import io
import urllib.request
from PIL import Image

def test_sources(comp, domain, slug):
    urls = [
        f"https://img.logo.dev/{domain}?token=pk_anonymous",
        f"https://logo.clearbit.com/{domain}",
        f"https://www.google.com/s2/favicons?domain={domain}&sz=256",
        f"https://unavatar.io/{domain}?fallback=false",
    ]
    print(f"\n--- {comp} ({domain}) ---")
    for u in urls:
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=5) as resp:
                data = resp.read()
                im = Image.open(io.BytesIO(data))
                print(f"URL: {u} -> size: {im.size}, mode: {im.mode}, format: {im.format}")
        except Exception as e:
            print(f"URL: {u} -> failed: {e}")

test_sources("Pure Storage", "purestorage.com", "purestorage")
test_sources("Rubrik", "rubrik.com", "rubrik")
test_sources("Datadog", "datadoghq.com", "datadog")
