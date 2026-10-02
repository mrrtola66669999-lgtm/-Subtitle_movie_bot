import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "99%" in line or "99" in line:
            if "progress" in line or "percent" in line or "text" in line or "caption" in line or "edit" in line:
                print(f"Line {idx}: {line.strip()}")
