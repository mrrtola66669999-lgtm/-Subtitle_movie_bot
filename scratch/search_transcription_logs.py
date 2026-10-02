import urllib.request
import json

url = "https://subtitle-movie-bot.onrender.com/debug-logs?t=1787052600"
try:
    with urllib.request.urlopen(url) as resp:
        data = json.loads(resp.read().decode('utf-8'))
        logs = data.get("logs", "")
        print("Searching for transcription attempts in logs...")
        count = 0
        for line in logs.split("\n"):
            if "Attempting Gemini transcription" in line or "successful using" in line or "failed with" in line:
                print(line)
                count += 1
        if count == 0:
            print("No transcription logs found in the current log buffer.")
except Exception as e:
    print(f"Error: {e}")
