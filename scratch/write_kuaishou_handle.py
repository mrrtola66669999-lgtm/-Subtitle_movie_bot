with open("bot.py", "r", encoding="utf-8") as f_in:
    with open("scratch/kuaishou_handle_lines.txt", "w", encoding="utf-8") as f_out:
        for idx, line in enumerate(f_in, 1):
            if "kuaishou" in line.lower() or "v.kuaishou.com" in line.lower() or "tiktok" in line.lower() or "vt.tiktok.com" in line.lower():
                f_out.write(f"Line {idx}: {line.strip()}\n")
print("Done! Lines written to scratch/kuaishou_handle_lines.txt")
