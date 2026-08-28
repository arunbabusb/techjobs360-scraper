# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "requests",
#     "python-dotenv",
# ]
# ///
import os
import requests
from dotenv import load_dotenv

load_dotenv()
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

url = f"https://generativelanguage.googleapis.com/v1beta/models?key={GEMINI_API_KEY}"
res = requests.get(url)
if res.status_code == 200:
    models = res.json().get('models', [])
    print("Available Gemini Models for your key:")
    for m in models:
        if "generateContent" in m.get("supportedGenerationMethods", []):
            print(f"- {m['name']}")
else:
    print(f"Failed to list models: {res.status_code} - {res.text}")
