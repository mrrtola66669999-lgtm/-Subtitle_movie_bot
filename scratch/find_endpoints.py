with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "@app." in line or "async def health" in line or "async def debug" in line:
            print(f"Line {idx}: {line.strip()}")
