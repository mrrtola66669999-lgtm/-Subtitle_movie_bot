with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "def handle_message" in line or "srt" in line.lower() and "def " in line:
            print(f"Line {idx}: {line.strip()}")
