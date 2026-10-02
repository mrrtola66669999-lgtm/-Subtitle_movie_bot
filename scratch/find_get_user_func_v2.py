import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    lines = f.readlines()
for idx, line in enumerate(lines):
    if "def get_user_premium_status" in line:
        print(f"Line {idx+1}:")
        for offset in range(25):
            if idx + offset < len(lines):
                print(lines[idx + offset].rstrip())
        break
