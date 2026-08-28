import requests, os
from dotenv import load_dotenv
load_dotenv()
url = 'https://generativelanguage.googleapis.com/v1beta/models/gemini-pro-latest:generateContent?key=' + os.getenv('GEMINI_API_KEY')
res = requests.post(url, json={'contents':[{'parts':[{'text':'Hello'}]}]})
print(res.status_code, res.text)
