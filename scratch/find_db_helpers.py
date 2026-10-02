import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    in_db = False
    lines = []
    for idx, line in enumerate(f, 1):
        if "def update_user_custom_api_key" in line or "def get_user" in line:
            in_db = True
        if in_db:
            lines.append(f"Line {idx}: {line}")
            if len(lines) > 80:
                break
    print("".join(lines))
