with open("bot.py", "r", encoding="utf-8") as f:
    content = f.read()

# 1. Remove user 8014153230 from expired_manual_ids
old_list = "1496387205, 8014153230,\n            5374417847"
new_list = "1496387205,\n            5374417847"

if old_list in content:
    content = content.replace(old_list, new_list)
    print("Successfully removed 8014153230 from expired list.")
else:
    # Try alternative format if newlines/spaces differ
    old_list_alt = "1496387205, 8014153230, 5374417847"
    new_list_alt = "1496387205, 5374417847"
    if old_list_alt in content:
        content = content.replace(old_list_alt, new_list_alt)
        print("Successfully removed 8014153230 from expired list (alt).")
    else:
        print("Error: Could not find 8014153230 in expired list.")

# 2. Append the new user update block at the end of the manual premium upgrades try block
target_anchor = """        # Adjust User 648541281 to exactly 29 days remaining (run once on startup)
        try:
            conn = sqlite3.connect(DB_FILE)
            cursor = conn.cursor()
            cursor.execute("UPDATE users SET is_premium = 1, premium_until = ? WHERE telegram_id = 648541281", (now + 29 * 86400,))
            conn.commit()
            conn.close()
            print("Successfully adjusted User ID 648541281 to 29 days Premium.")
        except Exception as adjust_err2:
            print(f"Failed to adjust User ID 648541281: {adjust_err2}")"""

replacement = target_anchor + """
            
        # Adjust User 8014153230 to exactly 23 days remaining (run once on startup)
        try:
            add_user(8014153230)
            conn = sqlite3.connect(DB_FILE)
            cursor = conn.cursor()
            cursor.execute("UPDATE users SET is_premium = 1, premium_until = ? WHERE telegram_id = 8014153230", (now + 23 * 86400,))
            conn.commit()
            conn.close()
            print("Successfully adjusted User ID 8014153230 to 23 days Premium.")
        except Exception as adjust_err3:
            print(f"Failed to adjust User ID 8014153230: {adjust_err3}")"""

if target_anchor in content:
    content = content.replace(target_anchor, replacement)
    print("Successfully added adjustment block for 8014153230.")
else:
    print("Error: Could not find target anchor block.")

with open("bot.py", "w", encoding="utf-8") as f:
    f.write(content)
