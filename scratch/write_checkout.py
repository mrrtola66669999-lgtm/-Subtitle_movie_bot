with open("bot.py", "r", encoding="utf-8") as f_in:
    with open("scratch/checkout_lines.txt", "w", encoding="utf-8") as f_out:
        for idx, line in enumerate(f_in, 1):
            if "buy_premium" in line or "checkout" in line.lower():
                f_out.write(f"Line {idx}: {line.strip()}\n")
print("Done! Lines written to scratch/checkout_lines.txt")
