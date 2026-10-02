import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    in_callback = False
    lines = []
    for idx, line in enumerate(f, 1):
        if "async def voice_selection_callback" in line:
            in_callback = True
        if in_callback:
            lines.append(f"Line {idx}: {line}")
            if len(lines) > 40:
                break
    print("".join(lines))
