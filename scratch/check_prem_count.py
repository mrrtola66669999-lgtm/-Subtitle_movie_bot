import sqlite3
import time
import os

DB_FILE = "/data/users_premium.db" if os.path.exists("/data") else "users_premium.db"
conn = sqlite3.connect(DB_FILE)
cursor = conn.cursor()

now = int(time.time())

# Old query count
cursor.execute("SELECT COUNT(*) FROM users WHERE is_premium = 1")
old_count = cursor.fetchone()[0]

# Accurate query count (filtering out expired users)
cursor.execute("""
    SELECT COUNT(*) FROM users 
    WHERE is_premium = 1 AND (premium_until > ? OR premium_until = 0 OR premium_until IS NULL)
""", (now,))
new_count = cursor.fetchone()[0]

print("Total rows in DB:", cursor.execute("SELECT COUNT(*) FROM users").fetchone()[0])
print("Old query premium count (includes expired):", old_count)
print("Accurate active premium count (non-expired):", new_count)

conn.close()
