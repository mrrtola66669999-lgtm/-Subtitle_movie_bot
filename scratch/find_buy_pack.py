import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    in_pack = False
    lines = []
    for idx, line in enumerate(f, 1):
        if 'data.startswith("buy_pack:")' in line or 'data.startswith(\'buy_pack:\')' in line:
            in_pack = True
        if in_pack:
            lines.append(f"Line {idx}: {line}")
            if len(lines) > 80:
                break
    print("".join(lines))
