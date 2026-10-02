import json

with open(r"C:\Users\TOLA168\.gemini\antigravity\brain\af32ca76-7d8c-4edb-a68c-e07b20f12e18\.system_generated\steps\3482\content.md", "r", encoding="utf-8") as f:
    text = f.read()
    # Find the JSON block
    start_idx = text.find('{"users":')
    if start_idx != -1:
        json_str = text[start_idx:]
        # Strip trailing characters if any
        end_idx = json_str.rfind('}')
        if end_idx != -1:
            json_str = json_str[:end_idx+1]
        data = json.loads(json_str)
        users = data.get("users", [])
        has_key_users = [u for u in users if u.get("custom_api_key")]
        print(f"Total users: {len(users)}")
        print(f"Users with custom keys: {has_key_users}")
    else:
        print("JSON not found in content.md")
