import os
from dotenv import load_dotenv

load_dotenv()

# Telegram Bot Token
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "YOUR_BOT_TOKEN")

# SQLite Database File
DB_FILE = "users_premium.db"

# Bakong API Config (Mock or Real values)
BAKONG_API_URL = os.getenv("BAKONG_API_URL", "https://api-bakong.nbc.gov.kh/v1/check_transaction")
BAKONG_API_KEY = os.getenv("BAKONG_API_KEY", "YOUR_BAKONG_API_KEY")
BAKONG_ACCOUNT_ID = os.getenv("BAKONG_ACCOUNT_ID", "your_bakong_account@id")

# Payment Options
PREMIUM_PRICE_USD = 5.0
