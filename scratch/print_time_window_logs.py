import urllib.request
import json

url = "https://subtitle-movie-bot.onrender.com/debug-logs?t=1786735100"
try:
    with urllib.request.urlopen(url) as resp:
        data = json.loads(resp.read().decode('utf-8'))
        logs = data.get("logs", "")
        # Print lines that contain timestamps between 07:20:00 and 07:24:00
        for line in logs.split("\n"):
            if "2026-08-18 07:2" in line or "Attempting Gemini transcription" in line or "Gemini transcription" in line:
                print(line)
except Exception as e:
    print(f"Error: {e}")
