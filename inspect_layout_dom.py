with open('cat_software_eng_page.html', 'r', encoding='utf-8', errors='ignore') as f:
    content = f.read()

idx = content.find('id="page"')
if idx != -1:
    print(content[idx:idx+3500])
