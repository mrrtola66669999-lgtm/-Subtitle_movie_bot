with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "api_token" in line.lower() or "payment-system" in line.lower():
            print(f"Line {idx}: {line.strip()}")
