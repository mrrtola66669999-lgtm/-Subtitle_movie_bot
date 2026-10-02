# 💎 KHQR (Bakong) Automated Payment Integration System (aiogram v3)

This is a complete, production-ready Python template integrating automated payment verification with NBC KHQR (Bakong) inside a Telegram bot built using **aiogram v3**.

## 📁 Project Structure

* [config.py](file:///c:/Users/TOLA168/OneDrive/Desktop/Bot%20Telegram%20TTS/bakong_payment_template/config.py): Contains bot tokens, API keys, SQLite database configuration, and Bakong API settings.
* [db.py](file:///c:/Users/TOLA168/OneDrive/Desktop/Bot%20Telegram%20TTS/bakong_payment_template/db.py): SQLite database schema initialization and operations (`users` table, queries, and activation status updates).
* [middleware.py](file:///c:/Users/TOLA168/OneDrive/Desktop/Bot%20Telegram%20TTS/bakong_payment_template/middleware.py): Access control middleware (`BaseMiddleware` subclass) that blocks non-premium users and triggers paywall interface overlays.
* [payment.py](file:///c:/Users/TOLA168/OneDrive/Desktop/Bot%20Telegram%20TTS/bakong_payment_template/payment.py): Async background polling manager with dynamic timer segments (15s/30s/60s intervals) and a manual verification event system.
* [bot.py](file:///c:/Users/TOLA168/OneDrive/Desktop/Bot%20Telegram%20TTS/bakong_payment_template/bot.py): Bot handler initialization and routing setup, handling `/start`, `/test`, purchase, manual check callbacks, and status edits.

## 🚀 How to Run

### 1. Install Dependencies
Make sure you have `aiogram` version 3 installed:
```bash
pip install aiogram aiohttp python-dotenv
```

### 2. Configure Environment Variables
Create a `.env` file in the root folder or update `config.py` with your Telegram Bot Token:
```env
TELEGRAM_BOT_TOKEN="YOUR_BOT_TOKEN"
BAKONG_API_URL="https://api-bakong.nbc.gov.kh/v1/check_transaction"
BAKONG_API_KEY="YOUR_KEY"
```

### 3. Run the Bot
Start the bot using python:
```bash
python -m bakong_payment_template.bot
```

---

## 💡 Key Architectural Details

### 1. Smart Interval Polling Flow (API Saver)
The polling loop in `payment.py` automatically scales down queries to prevent hitting API rate limits:
* **Minute 1**: Checks status every **15 seconds**.
* **Minutes 2-3**: Checks status every **30 seconds**.
* **Minutes 4-5**: Checks status every **60 seconds**.
* **After 5 Minutes**: Shuts down the background task and alerts the user with a payment timeout warning.

### 2. Thread-Safe Manual Verification (Zero-Overlap)
When the user clicks the `✅ ផ្ទៀងផ្ទាត់ (Verify)` button, the bot performs a manual check immediately.
* If the payment is still pending, the bot calls `manual_event.set()` to wake up the sleeping background task.
* This skips the remaining duration of the current interval timer, causing the background task to restart its loop interval immediately.
* This ensures the user gets immediate feedback on their click, and prevents overlapping API requests from concurrent execution loops.
