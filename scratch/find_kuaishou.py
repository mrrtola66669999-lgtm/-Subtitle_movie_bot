with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "kuaishou" in line.lower() or "v.kuaishou.com" in line.lower() or "download" in line.lower():
            if "def " in line or "async def" in line or "process" in line:
                print(f"Line {idx}: {line.strip()}")
