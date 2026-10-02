import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "def run_health_check" in line or "health_check" in line or "class Health" in line:
            print(f"Line {idx}: {line.strip()}")
