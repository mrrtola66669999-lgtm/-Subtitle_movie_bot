with open("bot.py", "r", encoding="utf-8") as f:
    content = f.read()

target1 = """        # Enforce quota check (exempt Admin 1043240083 from the daily limit)
        if user_id != 1043240083 and usage_count >= 15 and not (custom_key and custom_key.strip()):"""

replacement1 = """        # Enforce quota check (max 15 times per user per day including Admin)
        if usage_count >= 15 and not (custom_key and custom_key.strip()):"""

target2 = """        # Build the prioritized list of keys to try:
        # If Admin or under 15 uses -> Try admin's primary key first!
        # Otherwise -> Try custom key first, fallback to backup pool.
        keys_to_try = []
        if user_id == 1043240083 or usage_count < 15:"""

replacement2 = """        # Build the prioritized list of keys to try:
        # If under 15 uses -> Try admin's primary key first!
        # Otherwise -> Try custom key first, fallback to backup pool.
        keys_to_try = []
        if usage_count < 15:"""

target3 = """                if is_admin_used:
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

replacement3 = """                if is_admin_used:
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

# Check counts
c1 = content.count(target1)
c2 = content.count(target2)
c3 = content.count(target3)
print(f"Target 1 count: {c1}")
print(f"Target 2 count: {c2}")
print(f"Target 3 count: {c3}")

if c1 == 1 and c2 == 1 and c3 == 1:
    content = content.replace(target1, replacement1)
    content = content.replace(target2, replacement2)
    content = content.replace(target3, replacement3)
    with open("bot.py", "w", encoding="utf-8") as f:
        f.write(content)
    print("Successfully applied admin quota limit to bot.py!")
else:
    print("Error: Target blocks match counts are not exactly 1.")
