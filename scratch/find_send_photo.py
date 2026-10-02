import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "send_photo" in line or "sendPhoto" in line:
            print(f"Line {idx}: {line.strip()}")
