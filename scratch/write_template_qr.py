with open("bakong_payment_template/bot.py", "r", encoding="utf-8") as f_in:
    with open("scratch/template_qr_lines.txt", "w", encoding="utf-8") as f_out:
        for idx, line in enumerate(f_in, 1):
            if "qr" in line.lower() or "photo" in line.lower():
                f_out.write(f"Line {idx}: {line.strip()}\n")
print("Done! Lines written to scratch/template_qr_lines.txt")
