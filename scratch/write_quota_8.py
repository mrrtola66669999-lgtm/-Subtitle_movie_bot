with open("bot.py", "r", encoding="utf-8") as f_in:
    with open("scratch/quota_8_lines.txt", "w", encoding="utf-8") as f_out:
        for idx, line in enumerate(f_in, 1):
            if "8" in line or "៨" in line:
                if any(kw in line for kw in ["usage_count", "កូតា", "កម្រិត", " keys", "keys_to_try", "កំណត់"]):
                    f_out.write(f"Line {idx}: {line.strip()}\n")
print("Done! Lines written to scratch/quota_8_lines.txt")
