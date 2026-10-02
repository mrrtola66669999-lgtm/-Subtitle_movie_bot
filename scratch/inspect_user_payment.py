import sqlite3
import time

DB_FILE = "users_premium.db"

def inspect_user():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # 1. Inspect users table
    cursor.execute("SELECT * FROM users WHERE telegram_id = ?", (494669232,))
    user = cursor.fetchone()
    if user:
        print("=== Users Table Record ===")
        print(dict(user))
    else:
        print("No user found in users table for ID 494669232")
        
    # 2. Inspect pending_payments table
    cursor.execute("SELECT * FROM pending_payments WHERE telegram_id = ?", (494669232,))
    pending = cursor.fetchall()
    print("\n=== Pending Payments ===")
    for p in pending:
        print(dict(p))
        
    conn.close()

inspect_user()
