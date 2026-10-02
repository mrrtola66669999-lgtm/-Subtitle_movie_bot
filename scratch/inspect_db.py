import sqlite3
conn = sqlite3.connect("users_premium.db")
cursor = conn.cursor()
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cursor.fetchall()
print("Tables:", tables)
for t in tables:
    table_name = t[0]
    cursor.execute(f"PRAGMA table_info({table_name})")
    print(f"Schema for {table_name}:", cursor.fetchall())
conn.close()
