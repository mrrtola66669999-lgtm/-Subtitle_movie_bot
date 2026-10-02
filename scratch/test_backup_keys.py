import os
import urllib.request
import json

# Check if there is a local .env file
env_vars = {}
if os.path.exists(".env"):
    with open(".env", "r", encoding="utf-8") as f:
        for line in f:
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.strip().split("=", 1)
                env_vars[k.strip()] = v.strip().strip('"').strip("'")

# Get keys pool
pool_str = env_vars.get("GEMINI_API_KEY_POOL") or os.getenv("GEMINI_API_KEY_POOL")

if not pool_str:
    print("No GEMINI_API_KEY_POOL found in .env or environment variables.")
else:
    keys = [k.strip() for k in pool_str.split(",") if k.strip()]
    print(f"Found {len(keys)} backup keys in the pool. Testing them...")
    
    payload = {
        "contents": [
            {
                "parts": [
                    {"text": "Hello"}
                ]
            }
        ]
    }
    headers = {"Content-Type": "application/json"}
    
    for idx, key in enumerate(keys, 1):
        key_end = key[-6:] if len(key) > 6 else ""
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={key}"
        req = urllib.request.Request(url, data=json.dumps(payload).encode('utf-8'), headers=headers, method='POST')
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                res_data = json.loads(resp.read().decode('utf-8'))
                print(f"Key {idx} (...{key_end}): WORKING (200 OK)")
        except Exception as e:
            err_msg = ""
            if hasattr(e, 'read'):
                err_msg = e.read().decode('utf-8').strip()
            else:
                err_msg = str(e)
            print(f"Key {idx} (...{key_end}): FAILED: {err_msg[:120]}")
