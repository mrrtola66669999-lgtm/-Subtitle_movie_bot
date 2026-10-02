import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    in_det = False
    lines = []
    for idx, line in enumerate(f, 1):
        if "def detect_voice_and_clean_text" in line:
            in_det = True
        if in_det:
            lines.append(f"Line {idx}: {line}")
            if len(lines) > 40:
                break
    print("".join(lines))
