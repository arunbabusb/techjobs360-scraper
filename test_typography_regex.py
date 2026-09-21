import re
import sys

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

raw_html = '''
<div class="content-conclusion"><ul>
<li style="font-style: italic; font-size: 8pt;"><strong><em>Application Limit: </em></strong>Candidates may submit a maximum of 3 applications within a 6-month period.</li>
<li style="font-style: italic; font-size: 8pt;"><span style="font-size: 8pt;"><em><strong>Equal Opportunity Employer: </strong>Coinbase is an Equal Opportunity Employer.</em></span></li>
</ul></div>
'''

clean = re.sub(r'font-size:\s*[0-9]+(?:\.[0-9]+)?(?:pt|px);?', '', raw_html, flags=re.IGNORECASE)
clean = re.sub(r'font-style:\s*italic;?', '', clean, flags=re.IGNORECASE)
clean = re.sub(r'font-family:\s*[^;"]+;?', '', clean, flags=re.IGNORECASE)
clean = clean.replace('style=""', '').replace('style=" "', '')
print("CLEANED HTML:")
print(clean)
