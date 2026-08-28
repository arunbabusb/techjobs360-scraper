import re
data = open(r'C:\Users\arun\.gemini\antigravity\brain\e2268299-6b0c-417b-aca0-ab9ac0acdc94\.system_generated\steps\2538\content.md', 'r', encoding='utf-8').read()
imgs = re.findall(r'[a-zA-Z0-9_.-]+\.jpg', data)
for img in set(imgs):
    print(img)
