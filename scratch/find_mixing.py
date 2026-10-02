import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    in_mix = False
    lines = []
    for idx, line in enumerate(f, 1):
        if "def mix_audio" in line or "async def generate_dubbed_video" in line or "generate_dub" in line:
            in_mix = True
        if in_mix:
            lines.append(f"Line {idx}: {line}")
            if len(lines) > 85:
                break
    print("".join(lines))
