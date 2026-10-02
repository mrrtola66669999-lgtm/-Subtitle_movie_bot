import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

log_file = "bot_output.log"
if os.path.exists(log_file):
    print("Searching log file...")
    with open(log_file, "r", encoding="utf-8", errors="replace") as f:
        for idx, line in enumerate(f, 1):
            if any(term in line for term in ["payment", "webhook", "Verify", "1043240083", "bb6e8ef6e5247e3f732710b73e615565"]):
                print(f"Line {idx}: {line.strip()}")
else:
    print("Log file not found.")
