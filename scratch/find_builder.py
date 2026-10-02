import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "builder" in line or "build(" in line or "concurrent_updates" in line:
            print(f"Line {idx}: {line.strip()}")
