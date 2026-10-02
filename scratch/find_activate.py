import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    in_act = False
    lines = []
    for idx, line in enumerate(f, 1):
        if "def activate_user_premium" in line:
            in_act = True
        if in_act:
            lines.append(f"Line {idx}: {line}")
            if len(lines) > 40:
                break
    print("".join(lines))
