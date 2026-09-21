with open('cat_software_eng_page.html', 'r', encoding='utf-8', errors='ignore') as f:
    content = f.read()

idx = content.find('page-header')
if idx != -1:
    print(content[idx-300:idx+1500])
