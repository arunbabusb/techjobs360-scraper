import requests

# Test direct download with proper headers
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://commons.wikimedia.org/"
}

# Try the Alstom hydrogen train image that previously worked
test_url = "https://upload.wikimedia.org/wikipedia/commons/8/80/Alstom_Coradia_Wasserstoff-_und_Dieseltriebwagen_der_EVB_in_Bremerhaven.jpg"
res = requests.get(test_url, headers=headers, timeout=30)
print(f"Status: {res.status_code}")
print(f"Content-Type: {res.headers.get('content-type')}")
print(f"Content-Length: {len(res.content)} bytes")
