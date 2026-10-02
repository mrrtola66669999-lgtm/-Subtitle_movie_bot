with open("bot.py", "r", encoding="utf-8") as f_in:
    with open("scratch/failed_payment_lines.txt", "w", encoding="utf-8") as f_out:
        for idx, line in enumerate(f_in, 1):
            if "FAILED" in line or "ការទូទាត់ប្រាក់បរាជ័យ" in line or "check_md5" in line:
                f_out.write(f"Line {idx}: {line.strip()}\n")
print("Done")
