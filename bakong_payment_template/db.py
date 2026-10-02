import sqlite3
from bakong_payment_template.config import DB_FILE

def init_db():
    """Initializes the database and creates the users table."""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            telegram_id INTEGER PRIMARY KEY,
            is_premium BOOLEAN DEFAULT 0
        )
    """)
    conn.commit()
    conn.close()

def get_user(telegram_id: int):
    """Retrieves user details from database."""
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return dict(row)
    return None

def add_user(telegram_id: int):
    """Adds a new user to the database."""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO users (telegram_id, is_premium) VALUES (?, 0)", (telegram_id,))
        conn.commit()
    except sqlite3.IntegrityError:
        pass  # User already exists
    conn.close()

def activate_user_premium(telegram_id: int):
    """Activates premium status for a user."""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET is_premium = 1 WHERE telegram_id = ?", (telegram_id,))
    conn.commit()
    conn.close()
    print(f"Premium activated for User ID: {telegram_id}")

def deactivate_user_premium(telegram_id: int):
    """Deactivates premium status for a user (useful for testing/expiration)."""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET is_premium = 0 WHERE telegram_id = ?", (telegram_id,))
    conn.commit()
    conn.close()
