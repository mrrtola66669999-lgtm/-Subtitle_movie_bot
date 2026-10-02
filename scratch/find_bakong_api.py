import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    in_bakong = False
    lines = []
    for idx, line in enumerate(f, 1):
        if 'def call_bakong_api' in line:
            in_bakong = True
        if in_bakong:
            lines.append(f"Line {idx}: {line}")
            if len(lines) > 80:
                break
    print("".join(lines))
