import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "check_payment_and_update" in line and "def " not in line:
            print(f"Line {idx}: {line.strip()}")
