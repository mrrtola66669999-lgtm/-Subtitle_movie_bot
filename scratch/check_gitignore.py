import os
import subprocess

# Check if .gitignore exists
if os.path.exists(".gitignore"):
    with open(".gitignore", "r", encoding="utf-8") as f:
        print("Content of .gitignore:")
        print(f.read())
else:
    print(".gitignore does not exist.")

# Check git status for .env
try:
    res = subprocess.run(["git", "status", ".env"], capture_output=True, text=True)
    print("Git status for .env:")
    print(res.stdout)
except Exception as e:
    print("Error checking git status:", e)
