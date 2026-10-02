import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "is_premium" in line and idx < 2700:
            print(f"Line {idx}: {line.strip()}")
