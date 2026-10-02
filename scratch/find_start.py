import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    in_start = False
    lines = []
    for idx, line in enumerate(f, 1):
        if "async def start" in line:
            in_start = True
        if in_start:
            lines.append(f"Line {idx}: {line}")
            if len(lines) > 60:
                break
    print("".join(lines))
