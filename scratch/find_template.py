import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "Subtitle SRT" in line and ("បកប្រែ" in line or "Tag" in line):
            print(f"Line {idx}: {line.strip()}")
