import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "def get_user" in line or "is_premium" in line or "premium_until" in line:
            if "def " in line:
                print(f"Line {idx}: {line.strip()}")
