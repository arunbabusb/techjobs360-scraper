with open('snippet_206_v740.php', 'r', encoding='utf-8') as f:
    code = f.read()

idx_open = code.find('echo \'<style id="tj360-human-design-system"')
print('Style open at:', idx_open)
idx_close = code.find("</style>'", idx_open)
print('Style close at:', idx_close)
idx_ad = code.find('AdSense Auto-Ad Overlap Protection Shield')
print('Ad block at:', idx_ad)
print('Is ad block inside style string?', idx_open < idx_ad < idx_close)
