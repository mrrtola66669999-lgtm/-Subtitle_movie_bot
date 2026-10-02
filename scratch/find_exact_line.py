with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "usage_count >= 7" in line:
            print(f"Line {idx}: {line.strip()}")
