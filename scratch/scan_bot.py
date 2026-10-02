with open("bot.py", "r", encoding="utf-8") as f:
    in_webhook = False
    lines = []
    for idx, line in enumerate(f, 1):
        if "async def payment_webhook" in line or "@app.post(\"/webhook/payment\")" in line:
            in_webhook = True
        if in_webhook:
            lines.append(f"Line {idx}: {line}")
            if len(lines) > 80:
                break
    print("".join(lines))
