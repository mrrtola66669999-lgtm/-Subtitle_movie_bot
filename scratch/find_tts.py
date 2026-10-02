import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    in_tts = False
    lines = []
    for idx, line in enumerate(f, 1):
        if "async def synthesize" in line or "EdgeTTS" in line or "communicate" in line:
            in_tts = True
        if in_tts:
            lines.append(f"Line {idx}: {line}")
            if len(lines) > 80:
                break
    print("".join(lines))
