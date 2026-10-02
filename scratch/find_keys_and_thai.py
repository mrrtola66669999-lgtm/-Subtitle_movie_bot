import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "API_KEY" in line or "เพื่อ" in line or "Quota Exceeded" in line:
            print(f"Line {idx}: {line.strip()}")
