import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    in_handle = False
    lines = []
    for idx, line in enumerate(f, 1):
        if "async def handle_message" in line:
            in_handle = True
        if in_handle:
            lines.append(f"Line {idx}: {line}")
            if len(lines) > 80:
                break
    print("".join(lines))
