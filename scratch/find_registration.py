import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "set_key_command" in line or "del_key_command" in line:
            print(f"Line {idx}: {line.strip()}")
