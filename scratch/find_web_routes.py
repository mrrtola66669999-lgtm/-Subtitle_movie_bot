with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "def run_health_check_server" in line or "web.RouteTableDef" in line or "web.Application" in line:
            print(f"Line {idx}: {line.strip()}")
            for offset in range(1, 30):
                print(f"Line {idx+offset}: {f.readline().strip()}")
            break
