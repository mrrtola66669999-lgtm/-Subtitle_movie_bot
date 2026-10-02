with open("bot.py", "r", encoding="utf-8") as f_in:
    with open("scratch/verify_payment_lines.txt", "w", encoding="utf-8") as f_out:
        for idx, line in enumerate(f_in, 1):
            if "verify_payment" in line or "verify_payment:" in line:
                f_out.write(f"Line {idx}: {line.strip()}\n")
print("Done! Lines written to scratch/verify_payment_lines.txt")
