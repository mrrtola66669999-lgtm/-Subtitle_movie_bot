import sqlite3
conn = sqlite3.connect("users_premium.db")
cursor = conn.cursor()
cursor.execute("SELECT telegram_id, custom_api_key FROM users WHERE custom_api_key LIKE 'AIzaSy%' LIMIT 5")
rows = cursor.fetchall()
for r in rows:
    print(f"User {r[0]}: {r[1][:10]}...{r[1][-6:]}")
conn.close()
