import os
import sys

sys.stdout.reconfigure(encoding='utf-8')
target = "payment-system.dev"
for root, dirs, files in os.walk("."):
    for file in files:
        if file.endswith(".py") or file.endswith(".txt") or file.endswith(".md"):
            path = os.path.join(root, file)
            try:
                with open(path, "r", encoding="utf-8", errors="ignore") as f:
                    for idx, line in enumerate(f, 1):
                        if target in line:
                            print(f"{path} Line {idx}: {line.strip()}")
            except Exception:
                pass
