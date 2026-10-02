with open("bot.py", "r", encoding="utf-8") as f_in:
    with open("scratch/qr_msg_lines.txt", "w", encoding="utf-8") as f_out:
        for idx, line in enumerate(f_in, 1):
            if "កំពុងបង្កើត QR Code" in line or "QR Code សម្រាប់ទូទាត់ប្រាក់" in line:
                f_out.write(f"Line {idx}: {line.strip()}\n")
print("Done! Lines written to scratch/qr_msg_lines.txt")
