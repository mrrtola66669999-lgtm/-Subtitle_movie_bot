import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    in_debug = False
    lines = []
    for idx, line in enumerate(f, 1):
        if "/debug-logs" in line or "debug_logs" in line:
            in_debug = True
        if in_debug:
            lines.append(f"Line {idx}: {line}")
            if len(lines) > 50:
                break
    print("".join(lines))
