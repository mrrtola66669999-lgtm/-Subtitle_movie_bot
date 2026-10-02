import urllib.request
import json

url = "https://subtitle-movie-bot.onrender.com/debug-logs?t=1786738128"
try:
    with urllib.request.urlopen(url) as resp:
        data = json.loads(resp.read().decode('utf-8'))
        logs = data.get("logs", "")
        for line in logs.split("\n"):
            if "Attempting Gemini transcription" in line or "Gemini transcription successful" in line or "Gemini transcription failed" in line or "Starting REST upload" in line or "Cleaning up file" in line:
                print(line)
except Exception as e:
    print(f"Error: {e}")
