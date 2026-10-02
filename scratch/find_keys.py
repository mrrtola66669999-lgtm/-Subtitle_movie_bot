with open("bot.py", "r", encoding="utf-8", errors="ignore") as f:
    lines = f.readlines()

for idx, line in enumerate(lines):
    if "GEMINI_API_KEY" in line or "custom_key" in line or "backup_pool" in line or "transcribe_audio_to_srt" in line:
        print(f"{idx+1}: {line.strip()}")
