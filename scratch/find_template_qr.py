with open("bakong_payment_template/bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "qr" in line.lower() or "photo" in line.lower():
            print(f"Line {idx}: {line.strip()}")
