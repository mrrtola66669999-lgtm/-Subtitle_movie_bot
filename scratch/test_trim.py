import sys
sys.stdout.reconfigure(encoding='utf-8')
try:
    from pydub import AudioSegment
    from pydub.silence import detect_leading_silence
    print("Imports successful!")
except Exception as e:
    print(f"Error importing: {e}")
