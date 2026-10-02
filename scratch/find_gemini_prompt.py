import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    in_inst = False
    lines = []
    for idx, line in enumerate(f, 1):
        if "system_instruction" in line or "systemInstruction" in line or "system-instruction" in line:
            in_inst = True
        if in_inst:
            lines.append(f"Line {idx}: {line}")
            if len(lines) > 80:
                break
    print("".join(lines))
