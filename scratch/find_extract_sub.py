import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    in_sub = False
    lines = []
    for idx, line in enumerate(f, 1):
        if "def extract_subtitles_from_video" in line or "extract_subtitles" in line:
            in_sub = True
        if in_sub:
            lines.append(f"Line {idx}: {line}")
            if len(lines) > 40:
                break
    print("".join(lines))
