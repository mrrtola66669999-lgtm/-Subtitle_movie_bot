import sqlite3, os

for db_name in ['users_premium.db', 'database.db']:
    if os.path.exists(db_name):
        conn = sqlite3.connect(db_name)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [t[0] for t in cursor.fetchall()]
        print(f"=== {db_name} ===")
        print("Tables:", tables)
        if 'users' in tables:
            cursor.execute("SELECT COUNT(*) FROM users")
            print("Total users:", cursor.fetchone()[0])
            cursor.execute("SELECT telegram_id, is_premium, premium_until FROM users WHERE is_premium=1")
            prems = cursor.fetchall()
            print("Premium users count:", len(prems))
            for p in prems[:15]:
                print("  User ID:", p[0], "Expiry timestamp:", p[2])
        conn.close()
