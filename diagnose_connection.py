# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "requests"
# ]
# ///
import socket
import requests

domain = "www.avoltium.in"
print(f"Resolving DNS for {domain}...")
try:
    ip = socket.gethostbyname(domain)
    print(f"IP Address: {ip}")
except Exception as e:
    print(f"DNS Resolution failed: {e}")

print("Testing raw TCP connection to port 80 and 443...")
for port in [80, 443]:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(5)
    result = s.connect_ex((domain, port))
    if result == 0:
        print(f"Port {port} is OPEN.")
    else:
        print(f"Port {port} is CLOSED or unreachable (code {result}).")
    s.close()
