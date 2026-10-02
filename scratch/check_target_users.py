import json
import time
from datetime import datetime

with open("C:/Users/TOLA168/.gemini/antigravity/brain/af32ca76-7d8c-4edb-a68c-e07b20f12e18/.system_generated/steps/4673/content.md", "r", encoding="utf-8") as f:
    text = f.read()

json_start = text.find('{"users":')
if json_start != -1:
    json_str = text[json_start:]
    data = json.loads(json_str)
    users = data.get("users", [])
    
    target_ids = [6259201140, 1967360139]
    for u in users:
        if u.get("telegram_id") in target_ids:
            exp_ts = u.get("premium_until")
            dt = datetime.fromtimestamp(exp_ts) if exp_ts else None
            print(f"User ID: {u.get('telegram_id')}")
            print(f"  is_premium: {u.get('is_premium')}")
            print(f"  premium_until (timestamp): {exp_ts} ({dt})")
            print(f"  usage_count: {u.get('usage_count')}")
            print(f"  last_use_date: {u.get('last_use_date')}")
else:
    print("JSON not found.")
