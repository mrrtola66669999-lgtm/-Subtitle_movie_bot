with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "async def " in line and "_command" in line:
            print(f"Line {idx}: {line.strip()}")
