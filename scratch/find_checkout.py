with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "buy_premium" in line or "checkout" in line.lower():
            print(f"Line {idx}: {line.strip()}")
