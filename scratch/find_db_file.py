with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "db_file" in line.lower() or "sqlite3.connect" in line.lower():
            print(f"Line {idx}: {line.strip()}")
