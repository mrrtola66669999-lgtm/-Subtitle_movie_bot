with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "def check_payment_and_update" in line:
            print(f"Line {idx}: {line.strip()}")
            break
