import sqlite3
import os

DB_FILE = "/data/users_premium.db" if os.path.exists("/data") else "users_premium.db"
print("DB Path:", DB_FILE)
print("DB Exists:", os.path.exists(DB_FILE))

if os.path.exists(DB_FILE):
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # List tables
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = [row[0] for row in cursor.fetchall()]
    print("Tables:", tables)
    
    # Print schema of each table
    for table in tables:
        cursor.execute(f"PRAGMA table_info({table});")
        info = cursor.fetchall()
        print(f"\nTable '{table}' columns:")
        for col in info:
            print(f"  - {col['name']} ({col['type']})")
            
    # If there is a table tracking quota or usage, query the top users
    # Let's search for tables like 'user_quota', 'usage', etc.
    # We will write a general query to fetch top records from all tables
    for table in tables:
        try:
            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            count = cursor.fetchone()[0]
            print(f"\nTable '{table}' has {count} rows.")
            
            # Fetch top 10 rows ordered by usage or counts if columns exist
            cursor.execute(f"SELECT * FROM {table} LIMIT 15")
            rows = cursor.fetchall()
            print(f"Sample rows from '{table}':")
            for r in rows:
                print(dict(r))
        except Exception as e:
            print(f"Error querying table {table}: {e}")
            
    conn.close()
