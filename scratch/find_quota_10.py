with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "10" in line or "១០" in line:
            if "usage_count" in line or "កូតា" in line or "កម្រិត" in line or " keys" in line or "keys_to_try" in line:
                print(f"Line {idx}: {line.strip()}")
