import sqlite3

DB_FILE = "/data/users_premium.db"
conn = sqlite3.connect(DB_FILE)
conn.row_factory = sqlite3.Row
cursor = conn.cursor()
cursor.execute("SELECT custom_api_key FROM users WHERE telegram_id = 1043240083")
row = cursor.fetchone()
conn.close()

if row:
    key = row["custom_api_key"]
    print(f"Admin custom key: {key}")
else:
    print("Admin has no row in DB.")
