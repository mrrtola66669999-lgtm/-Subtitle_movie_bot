import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    in_verify = False
    lines = []
    for idx, line in enumerate(f, 1):
        if 'data.startswith("verify_payment:")' in line or 'data.startswith(\'verify_payment:\')' in line:
            in_verify = True
        if in_verify:
            lines.append(f"Line {idx}: {line}")
            if len(lines) > 80:
                break
    print("".join(lines))
