with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "def is_user_premium" in line:
            print(f"Line {idx}: {line.strip()}")
            for offset in range(1, 20):
                print(f"Line {idx+offset}: {f.readline().strip()}")
            break
