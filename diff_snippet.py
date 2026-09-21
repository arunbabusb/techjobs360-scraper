import difflib

with open('snippet_206_live.php', 'r', encoding='utf-8') as f:
    orig = f.readlines()

with open('snippet_206_v750.php', 'r', encoding='utf-8') as f:
    new = f.readlines()

diff = difflib.unified_diff(orig, new, fromfile='live', tofile='v750', lineterm='')
for line in list(diff)[:60]:
    print(line)
