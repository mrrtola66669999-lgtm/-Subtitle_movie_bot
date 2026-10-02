import urllib.request
import json

url = "https://subtitle-movie-bot.onrender.com/debug-logs?t=1786744000"
try:
    with urllib.request.urlopen(url) as resp:
        data = json.loads(resp.read().decode('utf-8'))
        logs = data.get("logs", "")
        for line in logs.split("\n"):
            if "V6Ppyw" in line:
                print(line)
except Exception as e:
    print(f"Error: {e}")
