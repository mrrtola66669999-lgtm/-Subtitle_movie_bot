import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    in_cb = False
    lines = []
    for idx, line in enumerate(f, 1):
        if "elif" in line and ("payment" in line.lower() or "verify" in line.lower() or "check" in line.lower()) and "callback" in f.name:
            pass
        if "voice_selection_callback" in line:
            in_cb = True
        if in_cb:
            if "verify" in line.lower() or "check" in line.lower() or "status" in line.lower():
                lines.append(f"Line {idx}: {line}")
            if len(lines) > 60 or "def main" in line:
                break
    print("".join(lines))
