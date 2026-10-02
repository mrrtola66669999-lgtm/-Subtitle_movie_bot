with open("bot.py", "r", encoding="utf-8") as f:
    lines = f.readlines()

# Verify the lines to make sure indices are correct
assert "# Enforce quota check" in lines[1884]
assert "keys_to_try.append((k, False))" in lines[1923]

replacement = """        # Enforce quota check (exempt Admin 1043240083 from the daily limit)
        if user_id != 1043240083 and usage_count >= 15 and not (custom_key and custom_key.strip()):
            await query.message.reply_text(
                "⚠️ **បងបានប្រើប្រាស់អស់កូតា ១៥ ដងសម្រាប់ថ្ងៃនេះហើយ!**\\n\\n"
                "👉 បងអាចកំណត់ API Key ផ្ទាល់ខ្លួនរបស់បងតាមរយៈបញ្ជា៖ `/setkey <API_KEY_របស់បង>` ដើម្បីបន្តប្រើប្រាស់បន្ថែមភ្លាមៗ។\\n"
                "*(ចំណាំ៖ កូតាឥតគិតថ្លៃ ១៥ ដងរបស់បង នឹងបើកជូនឡើងវិញនៅថ្ងៃស្អែកបាទ)*\\n\\n"
                "💡 *បញ្ជាក់៖* បងអាចបង្កើត API Key ថ្មីមួយដោយ**ឥតគិតថ្លៃ ១០០%** ក្នុងរយៈពេលតែ ១ នាទីតាមរយៈគេហទំព័រ [Google AI Studio](https://aistudio.google.com/) បាទ។",
                parse_mode="Markdown",
                disable_web_page_preview=True
            )
            return
            
        # Get primary admin key (the main paid key)
        admin_primary = os.getenv("GEMINI_API_KEY")
        
        # Get backup pool keys
        backup_pool = []
        admin_pool_str = os.getenv("GEMINI_API_KEY_POOL")
        if admin_pool_str:
            for k in admin_pool_str.split(","):
                k_clean = k.strip()
                if k_clean and k_clean != admin_primary:
                    backup_pool.append(k_clean)
                    
        # Build the prioritized list of keys to try:
        # 1. User's custom key first (to save Admin's paid key costs if set)
        # 2. Admin's primary paid key (GEMINI_API_KEY)
        # 3. Admin's backup pool keys (GEMINI_API_KEY_POOL)
        keys_to_try = []
        if custom_key and custom_key.strip():
            keys_to_try.append((custom_key.strip(), False))
        if admin_primary and admin_primary.strip():
            keys_to_try.append((admin_primary.strip(), True))
        for k in backup_pool:
            keys_to_try.append((k, False))
"""

# Replace the lines at index [1884:1924]
lines[1884:1924] = [replacement]

with open("bot.py", "w", encoding="utf-8") as f:
    f.writelines(lines)

print("Replacement complete successfully!")
