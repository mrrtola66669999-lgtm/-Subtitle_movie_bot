import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "token" in line.lower() and ("os.getenv" in line or "environ" in line or "os.environ" in line):
            print(f"Line {idx}: {line.strip()}")
