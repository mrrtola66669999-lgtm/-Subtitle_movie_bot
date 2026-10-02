import os
import sys

sys.stdout.reconfigure(encoding='utf-8')
for root, dirs, files in os.walk("."):
    for file in files:
        if file in [".env", "config.py", "settings.py"] or file.endswith(".env") or file.endswith(".json"):
            path = os.path.join(root, file)
            print(f"Found config file: {path}")
            try:
                with open(path, "r", encoding="utf-8", errors="ignore") as f:
                    print(f"Content of {path}:")
                    print(f.read())
            except Exception as e:
                print(f"Error reading {path}: {e}")
