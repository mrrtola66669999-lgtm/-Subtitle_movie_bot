import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    in_ext = False
    lines = []
    for idx, line in enumerate(f, 1):
        if "async def extract_and_send_original_audio" in line:
            in_ext = True
        if in_ext:
            lines.append(f"Line {idx}: {line}")
            if len(lines) > 80:
                break
    print("".join(lines))
