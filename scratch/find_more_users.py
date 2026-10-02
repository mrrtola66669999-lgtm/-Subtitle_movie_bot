import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "1260455071" in line or "47657271" in line or "648541281" in line:
            print(f"Line {idx}: {line.strip()}")
