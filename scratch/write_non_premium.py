with open("bot.py", "r", encoding="utf-8") as f_in:
    with open("scratch/non_premium_msg_handler.txt", "w", encoding="utf-8") as f_out:
        for idx, line in enumerate(f_in, 1):
            if "is_user_premium" in line or "is_premium" in line or "buy_premium" in line:
                if idx >= 1700 and idx <= 1900:
                    f_out.write(f"Line {idx}: {line.strip()}\n")
print("Done! Lines written to scratch/non_premium_msg_handler.txt")
