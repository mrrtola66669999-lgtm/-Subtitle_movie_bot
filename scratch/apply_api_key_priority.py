with open("bot.py", "r", encoding="utf-8") as f:
    content = f.read()

target1 = """        keys_to_try = []
        if custom_key and custom_key.strip():
            keys_to_try.append((custom_key.strip(), False))
        if admin_primary and admin_primary.strip():
            keys_to_try.append((admin_primary.strip(), True))
        for k in backup_pool:
            keys_to_try.append((k, False))"""

replacement1 = """        # Build the prioritized list of keys to try:
        # If Admin or under 15 uses -> Try admin's primary key first!
        # Otherwise -> Try custom key first, fallback to backup pool.
        keys_to_try = []
        if user_id == 1043240083 or usage_count < 15:
            if admin_primary and admin_primary.strip():
                keys_to_try.append((admin_primary.strip(), True))
            if custom_key and custom_key.strip():
                keys_to_try.append((custom_key.strip(), False))
            for k in backup_pool:
                keys_to_try.append((k, False))
        else:
            if custom_key and custom_key.strip():
                keys_to_try.append((custom_key.strip(), False))
            for k in backup_pool:
                keys_to_try.append((k, False))"""

target2 = """                if is_admin_used:
                    new_count = usage_count + 1
                    update_user_quota(user_id, new_count, current_date)
                    caption_text = (
                        f"📄 **នេះជាឯកសារ Subtitle SRT ខ្មែរដែលប្រព័ន្ធ AI បង្កើតជូនដោយស្វ័យប្រវត្តបាទ!**\\n"
                        f"*(ថ្ងៃនេះបងប្រើអស់ {new_count}/15 ដង | ថ្ងៃស្អែកបងអាចបន្តប្រើកូតាឥតគិតថ្លៃបានឡើងវិញបាទ)*"
                    )
                else:
                    caption_text = (
                        f"📄 **នេះជាឯកសារ Subtitle SRT ខ្មែរដែលប្រព័ន្ធ AI បង្កើតជូនដោយស្វ័យប្រវត្តបាទ!**\\n"
                        f"*(ដកចេញពី API Key ផ្ទាល់ខ្លួនរបស់បង)*"
                    )"""

replacement2 = """                if is_admin_used:
                    if user_id != 1043240083:
                        new_count = usage_count + 1
                        update_user_quota(user_id, new_count, current_date)
                        caption_text = (
                            f"📄 **នេះជាឯកសារ Subtitle SRT ខ្មែរដែលប្រព័ន្ធ AI បង្កើតជូនដោយស្វ័យប្រវត្តបាទ!**\\n"
                            f"*(ថ្ងៃនេះបងប្រើអស់ {new_count}/15 ដង | ថ្ងៃស្អែកបងអាចបន្តប្រើកូតាឥតគិតថ្លៃបានឡើងវិញបាទ)*"
                        )
                    else:
                        caption_text = (
                            f"📄 **នេះជាឯកសារ Subtitle SRT ខ្មែរដែលប្រព័ន្ធ AI បង្កើតជូនដោយស្វ័យប្រវត្តបាទ!**\\n"
                            f"*(ដកចេញពី API Key រួមរបស់ប្រព័ន្ធ Bot)*"
                        )
                else:
                    caption_text = (
                        f"📄 **នេះជាឯកសារ Subtitle SRT ខ្មែរដែលប្រព័ន្ធ AI បង្កើតជូនដោយស្វ័យប្រវត្តបាទ!**\\n"
                        f"*(ដកចេញពី API Key ផ្ទាល់ខ្លួនរបស់បង)*"
                    )"""

# Check counts
c1 = content.count(target1)
c2 = content.count(target2)
print(f"Target 1 count: {c1}")
print(f"Target 2 count: {c2}")

if c1 == 1 and c2 == 1:
    content = content.replace(target1, replacement1)
    content = content.replace(target2, replacement2)
    with open("bot.py", "w", encoding="utf-8") as f:
        f.write(content)
    print("Successfully refactored key priority logic in bot.py!")
else:
    print("Error: Target blocks match counts are not exactly 1.")
