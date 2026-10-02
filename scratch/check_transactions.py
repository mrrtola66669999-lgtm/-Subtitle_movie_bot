import sqlite3
import os

DB_FILE = "/data/users_premium.db" if os.path.exists("/data") else "users_premium.db"
conn = sqlite3.connect(DB_FILE)
cursor = conn.cursor()

# Get table schema
cursor.execute("PRAGMA table_info(pending_payments)")
print("Pending payments schema:", cursor.fetchall())

# Query all records
cursor.execute("SELECT * FROM pending_payments")
rows = cursor.fetchall()
print("\nTotal pending payments in DB:", len(rows))
for r in rows[-15:]:
    print(r)

conn.close()
