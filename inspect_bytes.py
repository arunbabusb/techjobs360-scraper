import urllib.request

req = urllib.request.Request("https://www.techjobs360.com/salesforce-developer-at-pure-storage/", headers={"User-Agent": "Mozilla/5.0"})
with urllib.request.urlopen(req) as resp:
    raw_bytes = resp.read()

# Search for "LOCATION"
loc_idx = raw_bytes.find(b"LOCATION")
if loc_idx != -1:
    snippet_bytes = raw_bytes[loc_idx-30:loc_idx+20]
    print("Bytes around LOCATION:", snippet_bytes)
    print("Hex representation:", snippet_bytes.hex())
