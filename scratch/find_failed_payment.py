with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "FAILED" in line or "ការទូទាត់ប្រាក់បរាជ័យ" in line or "check_md5" in line:
            print(f"Line {idx}: {line.strip()}")
