import sqlite3
import time
from datetime import datetime

DB_FILE = "users_premium.db"

conn = sqlite3.connect(DB_FILE)
conn.row_factory = sqlite3.Row
cursor = conn.cursor()
cursor.execute("SELECT * FROM users WHERE is_premium = 1 OR premium_until > 0")
rows = cursor.fetchall()
conn.close()

now = int(time.time())
print(f"Current server time: {now} ({datetime.fromtimestamp(now)})")
print(f"Total premium users in DB: {len(rows)}")
for row in rows:
    expiry = row['premium_until']
    rem = expiry - now if expiry else 0
    print(f"ID: {row['telegram_id']}, is_premium: {row['is_premium']}, premium_until: {expiry} (remaining: {rem}s / {rem/3600:.2f}h), usage_count: {row['usage_count']}")
