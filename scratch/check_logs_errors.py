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
        print("Searching logs for errors/exceptions:")
        for line in logs.split("\n"):
            if "Error" in line or "Exception" in line or "fail" in line.lower() or "traceback" in line.lower():
                print(line)
except Exception as e:
    print(f"Error fetching logs: {e}")
