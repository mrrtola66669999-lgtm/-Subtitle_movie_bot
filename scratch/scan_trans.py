import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    in_trans = False
    lines = []
    for idx, line in enumerate(f, 1):
        if "async def transcribe_audio_to_srt" in line:
            in_trans = True
        if in_trans:
            lines.append(f"Line {idx}: {line}")
            if len(lines) > 80:
                break
    print("".join(lines))
