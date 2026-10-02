import urllib.request
import json

url = "https://subtitle-movie-bot.onrender.com/debug-logs?t=1786744000"
try:
    with urllib.request.urlopen(url) as resp:
        data = json.loads(resp.read().decode('utf-8'))
        logs = data.get("logs", "")
        keys = ["Zy88bw", "Mp4xAg", "FA_8qQ", "ObCJ0A", "-GUc2A", "D0zQ8g", "NaEqxQ"]
        for line in logs.split("\n"):
            if any(k in line for k in keys):
                print(line)
except Exception as e:
    print(f"Error: {e}")
