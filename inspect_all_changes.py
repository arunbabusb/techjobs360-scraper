with open('snippet_206_live.php', 'r', encoding='utf-8') as f:
    live = f.read()

with open('snippet_206_v750.php', 'r', encoding='utf-8') as f:
    v750 = f.read()

import difflib
diff = list(difflib.ndiff(live.splitlines(keepends=True), v750.splitlines(keepends=True)))
changes = [d for d in diff if d.startswith('+ ') or d.startswith('- ')]
print(f'Total change lines: {len(changes)}')
for c in changes:
    print(c, end='')
