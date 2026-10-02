import sqlite3
import time
from datetime import datetime, timezone, timedelta

DB_FILE = "users_premium.db"
conn = sqlite3.connect(DB_FILE)
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

cursor.execute("SELECT * FROM users_premium WHERE telegram_id = ?", (8188275889,))
user = cursor.fetchone()
if user:
    prem_until = user["premium_until"]
    is_premium = user["is_premium"]
    current_time = time.time()
    
    cambodia_tz = timezone(timedelta(hours=7))
    until_dt = datetime.fromtimestamp(prem_until, tz=cambodia_tz) if prem_until else None
    now_dt = datetime.fromtimestamp(current_time, tz=cambodia_tz)
    
    print(f"User ID: 8188275889")
    print(f"Is Premium (DB): {is_premium}")
    print(f"Premium Until (Timestamp): {prem_until}")
    print(f"Premium Until (Date): {until_dt.strftime('%Y-%m-%d %H:%M:%S') if until_dt else 'N/A'}")
    print(f"Current Time (Date): {now_dt.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Remaining Hours: {(prem_until - current_time) / 3600:.2f} hours")
else:
    print("User 8188275889 not found in database.")

conn.close()
