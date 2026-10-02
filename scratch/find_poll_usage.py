import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    in_poll = False
    lines = []
    for idx, line in enumerate(f, 1):
        if "payment_polling_task" in line:
            in_poll = True
        if in_poll:
            lines.append(f"Line {idx}: {line}")
            if len(lines) > 85:
                break
    print("".join(lines))
