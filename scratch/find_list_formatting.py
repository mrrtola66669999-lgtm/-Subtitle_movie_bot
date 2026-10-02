import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "User" in line and "at" in line and "day" in line: # Formatting pattern
            print(f"Line {idx}: {line.strip()}")
        elif "tg://user?id=" in line or "view_premium" in line or "បញ្ជីគណនី Premium" in line:
            print(f"Line {idx}: {line.strip()}")
