import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "run_polling" in line or "run_webhook" in line or "webhook" in line:
            print(f"Line {idx}: {line.strip()}")
