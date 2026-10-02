with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "update users set is_premium = 1" in line.lower() or "is_premium = 1" in line.lower():
            print(f"Line {idx}: {line.strip()}")
