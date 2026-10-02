import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "៧ ថ្ងៃ" in line or "7" in line and "5.00" in line or "price_map" in line:
            print(f"Line {idx}: {line.strip()}")
