with open(r"C:\Users\TOLA168\.gemini\antigravity\brain\af32ca76-7d8c-4edb-a68c-e07b20f12e18\.system_generated\steps\6207\content.md", "r", encoding="utf-8") as f:
    content = f.read()
    import json
    # Extract the JSON response part from the markdown
    json_start = content.find('{"db_file_path"')
    if json_start != -1:
        data = json.loads(content[json_start:])
        users = data.get("premium_users", [])
        for u in users:
            if u.get("telegram_id") == 1043240083:
                print(u)
