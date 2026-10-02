import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    in_proc = False
    lines = []
    for idx, line in enumerate(f, 1):
        if "async def process_video_file" in line:
            in_proc = True
        if in_proc:
            lines.append(f"Line {idx}: {line}")
            if len(lines) > 60:
                break
    print("".join(lines))
