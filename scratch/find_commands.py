with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "setmycommands" in line.lower() or "set_my_commands" in line.lower() or "commands" in line.lower():
            if "async def" in line or "register" in line or "application" in line:
                print(f"Line {idx}: {line.strip()}")
