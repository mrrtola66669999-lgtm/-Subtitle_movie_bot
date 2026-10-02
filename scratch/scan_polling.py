with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "active_payments" in line or "start_payment_polling" in line:
            print(f"Line {idx}: {line.strip()}")
