import sys

# Ensure UTF-8 encoding for reading and writing files
sys.stdout.reconfigure(encoding='utf-8')

with open("bot.py", "r", encoding="utf-8") as f:
    content = f.read()

# Verify the occurrences before replacing
replacements = [
    ("usage_count >= 7", "usage_count >= 15"),
    ("បងបានប្រើប្រាស់អស់កូតា ៧ ដង", "បងបានប្រើប្រាស់អស់កូតា ១៥ ដង"),
    ("កូតាឥតគិតថ្លៃ ៧ ដងរបស់បង", "កូតាឥតគិតថ្លៃ ១៥ ដងរបស់បង"),
    ("used for the 7 free daily quotas", "used for the 15 free daily quotas"),
    ("usage_count < 7", "usage_count < 15"),
    ("{new_count}/7 ដង", "{new_count}/15 ដង"),
    ("{usage_count} / 7 ដង", "{usage_count} / 15 ដង"),
    ("ប្រើប្រាស់អស់ ៧ ដងហើយ", "ប្រើប្រាស់អស់ ១៥ ដងហើយ")
]

for target, replacement in replacements:
    count = content.count(target)
    print(f"Target: '{target}' -> Found {count} times.")
    if count > 0:
        content = content.replace(target, replacement)

with open("bot.py", "w", encoding="utf-8", newline="\r\n") as f:
    f.write(content)

print("Replacements completed successfully!")
