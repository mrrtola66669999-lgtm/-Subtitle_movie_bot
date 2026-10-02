with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "verify_payment" in line or "verify_payment:" in line:
            print(f"Line {idx}: {line.strip()}")
