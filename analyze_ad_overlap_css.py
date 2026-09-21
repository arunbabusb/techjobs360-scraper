import requests
import re

# Let's inspect all CSS on https://www.techjobs360.com/category/software-engineering/
with open('cat_software_eng_page.html', 'r', encoding='utf-8', errors='ignore') as f:
    html = f.read()

# Let's check all CSS applied to .page-header, .page-title, h1, header, #content, .site-content
styles = re.findall(r'<style[^>]*>(.*?)</style>', html, re.DOTALL)
combined_css = '\n'.join(styles)

print('--- Searching for page-header rules ---')
for block in re.findall(r'([^{}]*page-header[^{}]*\{[^{}]*\})', combined_css):
    print(block.strip())

print('--- Searching for page-title rules ---')
for block in re.findall(r'([^{}]*page-title[^{}]*\{[^{}]*\})', combined_css):
    print(block.strip())

print('--- Searching for site-content rules ---')
for block in re.findall(r'([^{}]*site-content[^{}]*\{[^{}]*\})', combined_css):
    print(block.strip())

print('--- Searching for google or ad rules ---')
for block in re.findall(r'([^{}]*(?:google|adsbygoogle|aswift)[^{}]*\{[^{}]*\})', combined_css):
    print(block.strip())
