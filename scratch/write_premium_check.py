with open("bot.py", "r", encoding="utf-8") as f_in:
    with open("scratch/premium_check_lines.txt", "w", encoding="utf-8") as f_out:
        for idx, line in enumerate(f_in, 1):
            if "is_premium" in line or "premium_until" in line:
                f_out.write(f"Line {idx}: {line.strip()}\n")
print("Done! Lines written to scratch/premium_check_lines.txt")
