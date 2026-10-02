with open(r"C:\Users\TOLA168\.gemini\antigravity\brain\af32ca76-7d8c-4edb-a68c-e07b20f12e18\.system_generated\steps\6245\content.md", "r", encoding="utf-8") as f:
    content = f.read()
    import json
    json_start = content.find('{"users"')
    if json_start != -1:
        data = json.loads(content[json_start:])
        users = data.get("users", [])
        found = False
        for u in users:
            if u.get("telegram_id") == 8344016716:
                print(u)
                found = True
        if not found:
            print("User 8344016716 not found in debug-db!")
    else:
        print("JSON not found in content!")
