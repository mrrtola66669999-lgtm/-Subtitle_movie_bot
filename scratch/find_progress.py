with open("bot.py", "r", encoding="utf-8") as f_in:
    for idx, line in enumerate(f_in, 1):
        if "99%" in line or "រង់ចាំ..." in line or "progress" in line.lower():
            if "await" in line or "edit" in line or "text" in line:
                print(f"Line {idx}: {line.strip()}")
