import sqlite3
import os

DB_FILE = "users_premium.db"
print("DB exists:", os.path.exists(DB_FILE))
if os.path.exists(DB_FILE):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()
    print("Tables in DB:", tables)
    conn.close()
