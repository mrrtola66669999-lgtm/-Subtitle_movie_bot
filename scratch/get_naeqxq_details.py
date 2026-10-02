import urllib.request
import json

url = "https://subtitle-movie-bot.onrender.com/debug-logs?t=1786738260"
try:
    with urllib.request.urlopen(url) as resp:
        data = json.loads(resp.read().decode('utf-8'))
        logs = data.get("logs", "")
        lines = logs.split("\n")
        for idx, line in enumerate(lines):
            if "Gemini transcription failed with key ending in ...NaEqxQ" in line:
                # Print this line and the next 10 lines
                for offset in range(12):
                    if idx + offset < len(lines):
                        print(lines[idx + offset])
except Exception as e:
    print(f"Error: {e}")
