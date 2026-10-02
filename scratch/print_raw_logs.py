import urllib.request
import json

url = "https://subtitle-movie-bot.onrender.com/debug-logs?t=1786738128"
try:
    with urllib.request.urlopen(url) as resp:
        data = json.loads(resp.read().decode('utf-8'))
        logs = data.get("logs", "")
        # Print all lines starting from 08:00:00 UTC
        lines = logs.split("\n")
        print(f"Total lines: {len(lines)}")
        for line in lines:
            if "2026-08-18 08:" in line or "Gemini" in line or "REST" in line or "transcription" in line:
                print(line)
except Exception as e:
    print(f"Error: {e}")
