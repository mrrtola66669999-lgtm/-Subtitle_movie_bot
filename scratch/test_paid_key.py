import urllib.request
import json

api_key = "AQ.Ab8RN6LDGJqPMIHe2VWpMiFGPobxLqvbGWwKCUqZwEU-NaEqxQ"
models = ["gemini-2.5-flash", "gemini-flash-latest"]

payload = {
    "contents": [
        {
            "parts": [
                {"text": "Hello, respond with 'Active' if you can read this."}
            ]
        }
    ]
}

headers = {"Content-Type": "application/json"}

for model in models:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    print(f"\nTesting model {model}...")
    req = urllib.request.Request(url, data=json.dumps(payload).encode('utf-8'), headers=headers, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            res_data = json.loads(resp.read().decode('utf-8'))
            text = res_data["candidates"][0]["content"]["parts"][0]["text"]
            print(f"Success on {model}! Gemini response:")
            print(text.strip())
    except Exception as e:
        print(f"Failed for {model}:")
        if hasattr(e, 'read'):
            print(e.read().decode('utf-8').strip())
        else:
            print(e)
