import os
import requests

api_key = os.getenv("GEMINI_API_KEY", "AQ.Ab6RNLGDGjqPMIHe2VMpMi1FGPobxLqvbGWwKCUqZwEU-NaEqxQ")
url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={api_key}"

headers = {'Content-Type': 'application/json'}
data = {
    "contents": [{"parts": [{"text": "Hello"}]}]
}

try:
    response = requests.post(url, headers=headers, json=data)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text}")
except Exception as e:
    print(f"Error testing key: {e}")
