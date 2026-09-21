with open('snippet_206_v740.php', 'r', encoding='utf-8') as f:
    code = f.read()

idx_open = code.find('echo \'<style id="tj360-human-design-system"')
idx_close = code.find("</style>'", idx_open)
css = code[idx_open:idx_close]

lines_with_gt = [line for line in css.split('\n') if '>' in line]
print('Lines with > in existing CSS:', len(lines_with_gt))
for l in lines_with_gt[:5]:
    print('  ', l)
