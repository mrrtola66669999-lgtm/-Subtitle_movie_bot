import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "def get_user_premium_status" in line:
            # Print next 20 lines
            print(f"Line {idx}: {line.strip()}")
            for offset in range(1, 20):
                print(f"Line {idx+offset}: {f.readline().strip()}")
            break
