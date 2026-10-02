import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "7" in line and ("usage_count" in line or "កូតា" in line or "ដង" in line or "caption" in line or "quota" in line):
            print(f"Line {idx}: {line.strip()}")
