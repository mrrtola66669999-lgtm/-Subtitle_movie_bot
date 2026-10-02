import json
import time

with open("C:/Users/TOLA168/.gemini/antigravity/brain/af32ca76-7d8c-4edb-a68c-e07b20f12e18/.system_generated/steps/4673/content.md", "r", encoding="utf-8") as f:
    text = f.read()

json_start = text.find('{"users":')
if json_start != -1:
    json_str = text[json_start:]
    data = json.loads(json_str)
    users = data.get("users", [])
    
    now = int(time.time())
    
    # Let's count active premium
    active_premium = []
    expired_premium = []
    
    for u in users:
        if u.get("is_premium") == 1:
            expiry = u.get("premium_until", 0)
            if expiry is None:
                expiry = 0
            if expiry == 0 or expiry > now:
                active_premium.append(u)
            else:
                expired_premium.append(u)
                
    print("Total registered users in file:", len(users))
    print("Total premium flagged in DB:", len(active_premium) + len(expired_premium))
    print("True active premium users:", len(active_premium))
    print("Expired premium users:", len(expired_premium))
    
    # Print a few expired users as example
    print("\nSample expired users:")
    for u in expired_premium[:5]:
        print(u)
else:
    print("JSON not found.")
