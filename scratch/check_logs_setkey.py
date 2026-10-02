import sys
sys.stdout.reconfigure(encoding='utf-8')
import urllib.request
import json

url = "https://subtitle-movie-bot.onrender.com/debug-logs?t=1785264000"
try:
    with urllib.request.urlopen(url) as response:
        html = response.read().decode('utf-8')
        data = json.loads(html)
        logs = data.get("logs", "")
        print("Searching logs for setkey:")
        found = False
        for line in logs.split("\n"):
            if "setkey" in line or "set_key" in line or "Command" in line or "Handler" in line:
                print(line)
                found = True
        if not found:
            print("No matching lines in current 10KB logs.")
except Exception as e:
    print(f"Error fetching logs: {e}")
