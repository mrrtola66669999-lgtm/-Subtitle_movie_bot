import sys
sys.stdout.reconfigure(encoding='utf-8')
with open("bot.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, 1):
        if "def transcribe_audio_to_srt(" in line:
            print(f"Line {idx}: {line.strip()}")
