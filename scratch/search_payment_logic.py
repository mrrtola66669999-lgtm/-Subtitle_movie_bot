import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "buy_pack" in line or "check_payment" in line or "pending_payment" in line or "webhook" in line:
            if "def " in line or "await " in line:
                print(f"Line {idx}: {line.strip()}")
