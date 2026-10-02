with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "kuaishou" in line.lower() and "handle_message" in f.readline():
            print(f"Line {idx}: {line.strip()}")
        # Check general lines in handle_message checking for links
        if idx >= 1600 and idx <= 1800:
            if "kuaishou" in line.lower() or "v.kuaishou.com" in line.lower() or "link" in line.lower():
                print(f"Line {idx}: {line.strip()}")
