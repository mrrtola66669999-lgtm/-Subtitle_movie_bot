import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "buy_pack" in line or "buy_premium" in line or "គម្រោង" in line:
            if "InlineKeyboardButton" in line:
                print(f"Line {idx}: {line.strip()}")
