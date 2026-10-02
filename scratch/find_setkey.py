import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    in_set = False
    lines = []
    for idx, line in enumerate(f, 1):
        if "async def set_key" in line or "async def setkey" in line or "set_key_command" in line:
            in_set = True
        if in_set:
            lines.append(f"Line {idx}: {line}")
            if len(lines) > 60:
                break
    print("".join(lines))
