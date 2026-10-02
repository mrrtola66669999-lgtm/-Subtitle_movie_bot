import json

with open("C:/Users/TOLA168/.gemini/antigravity/brain/af32ca76-7d8c-4edb-a68c-e07b20f12e18/.system_generated/steps/4673/content.md", "r", encoding="utf-8") as f:
    text = f.read()

# Locate the json block
json_start = text.find('{"users":')
if json_start != -1:
    json_str = text[json_start:]
    data = json.loads(json_str)
    users = data.get("users", [])
    print("Total registered users:", len(users))
    
    premium_users = [u for u in users if u.get("is_premium") == 1]
    print("Total premium users:", len(premium_users))
    
    # Active today
    import time
    active_today = [u for u in users if u.get("last_use_date") == "2026-08-14" or (u.get("usage_count") or 0) > 0]
    print("Active users today:", len(active_today))
else:
    print("JSON block not found.")
