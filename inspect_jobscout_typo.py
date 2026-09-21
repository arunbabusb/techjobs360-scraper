import urllib.request
import re

req = urllib.request.Request("https://www.techjobs360.com/wp-content/themes/jobscout/style.css", headers={"User-Agent": "Mozilla/5.0"})
with urllib.request.urlopen(req) as resp:
    css = resp.read().decode("utf-8", errors="ignore")

# Find entry-content and typography rules in JobScout
for rule in re.findall(r'(\.entry-content[^{]*\{[^}]+\})', css):
    print(rule)

print("\n--- Heading rules in JobScout ---")
for rule in re.findall(r'((?:h1|h2|h3|h4|h5|h6)[^{]*\{[^}]+\})', css)[:5]:
    print(rule)

print("\n--- Body / Paragraph rules in JobScout ---")
for rule in re.findall(r'(body[^{]*\{[^}]+\})', css):
    if "font" in rule or "color" in rule:
        print(rule)
