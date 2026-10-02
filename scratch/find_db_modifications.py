with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "premium_until" in line and ("+" in line or "update" in line or "set" in line or "execute" in line):
            print(f"Line {idx}: {line.strip()}")
