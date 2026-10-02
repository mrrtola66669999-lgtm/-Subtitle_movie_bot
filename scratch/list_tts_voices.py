import os
from google.cloud import texttospeech

def main():
    # Load credentials if env is set, or try default
    try:
        client = texttospeech.TextToSpeechClient()
        voices = client.list_voices()
        
        print("Available voices for Khmer (km-KH):")
        found = False
        for voice in voices.voices:
            for language_code in voice.language_codes:
                if language_code.startswith("km-"):
                    found = True
                    print(f"Name: {voice.name}")
                    print(f"  Gender: {voice.ssml_gender.name}")
                    print(f"  Rate: {voice.natural_sample_rate_hertz}Hz")
                    print(f"  Supported codes: {voice.language_codes}")
        if not found:
            print("No km-KH voices found in the response.")
    except Exception as e:
        print("Error listing voices:", e)

if __name__ == "__main__":
    main()
