import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "premium_until" in line and "now" in line and "if " in line:
            print(f"Line {idx}: {line.strip()}")
