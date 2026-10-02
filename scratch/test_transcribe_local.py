import asyncio
import subprocess
import os
import traceback
import aiohttp
import json

async def transcribe_audio_to_srt(mp3_path: str, api_key: str) -> str:
    """Uploads the MP3 to Google Gemini API using direct REST API to bypass Discovery Service incompatibilities."""
    file_size = os.path.getsize(mp3_path)
    clean_key = api_key.strip().strip('"').strip("' ")
    
    # 1. Start Resumable Upload
    start_url = f"https://generativelanguage.googleapis.com/upload/v1beta/files?key={clean_key}"
    start_headers = {
        "X-Goog-Upload-Protocol": "resumable",
        "X-Goog-Upload-Command": "start",
        "X-Goog-Upload-Header-Content-Length": str(file_size),
        "X-Goog-Upload-Header-Content-Type": "audio/mp3",
        "Content-Type": "application/json"
    }
    metadata = {"file": {"display_name": "audio_dialogue"}}
    
    async with aiohttp.ClientSession() as session:
        print(f"Starting REST upload for {mp3_path}...")
        async with session.post(start_url, headers=start_headers, json=metadata) as resp:
            if resp.status != 200:
                err_text = await resp.text()
                raise Exception(f"Failed to start upload (Status {resp.status}): {err_text}")
            upload_url = resp.headers.get("x-goog-upload-url")
            
        # 2. Upload File Bytes
        with open(mp3_path, 'rb') as f:
            file_bytes = f.read()
            
        upload_headers = {
            "Content-Length": str(file_size),
            "X-Goog-Upload-Offset": "0",
            "X-Goog-Upload-Command": "upload, finalize"
        }
        print("Uploading bytes via REST...")
        async with session.post(upload_url, headers=upload_headers, data=file_bytes) as resp:
            if resp.status not in (200, 201):
                err_text = await resp.text()
                raise Exception(f"Failed to upload bytes (Status {resp.status}): {err_text}")
            res_json = json.loads(await resp.text())
            file_uri = res_json["file"]["uri"]
            file_name = res_json["file"]["name"]
            
        try:
            # 3. Poll File State until ACTIVE
            get_url = f"https://generativelanguage.googleapis.com/v1beta/{file_name}?key={clean_key}"
            print("Waiting for audio processing to become ACTIVE...")
            for attempt in range(45):
                async with session.get(get_url) as resp:
                    if resp.status == 200:
                        status_json = json.loads(await resp.text())
                        state = status_json.get("state")
                        if state == "ACTIVE":
                            break
                        elif state == "FAILED":
                            raise Exception("Gemini file processing failed on server.")
                    else:
                        err_text = await resp.text()
                        raise Exception(f"Failed to check file status (Status {resp.status}): {err_text}")
                await asyncio.sleep(2)
                
            # 4. Generate Content (transcribe and translate to Khmer SRT)
            # Use gemini-3.5-flash for maximum reliability and speed
            generate_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash:generateContent?key={clean_key}"
            prompt = (
                "You are an expert audio subtitler and translator.\n"
                "Please listen to the attached audio file (which contains Chinese dialogue).\n"
                "1. Transcribe the dialogue and translate it accurately into Khmer.\n"
                "2. Detect the gender of the speaker for each dialogue block: Male or Female.\n"
                "3. Format the final output strictly as a valid SubRip (.srt) subtitle file.\n"
                "4. For each subtitle block, prepend '(ប្រុស) ' if the speaker is Male, or '(ស្រី) ' if the speaker is Female to the Khmer text.\n"
                "   Example format:\n"
                "   1\n"
                "   00:00:01,230 --> 00:00:03,500\n"
                "   (ស្រី) សួស្តីបងប្រុស!\n\n"
                "   2\n"
                "   00:00:03,600 --> 00:00:05,800\n"
                "   (ប្រុស) បាទ សួស្តី តើមានការអីមែនទេ?\n\n"
                "5. Return ONLY the raw valid SRT text. Do not wrap it in markdown code blocks like ```srt or ```. Start immediately with '1'."
            )
            
            payload = {
                "contents": [
                    {
                        "parts": [
                            {
                                "fileData": {
                                    "mimeType": "audio/mp3",
                                    "fileUri": file_uri
                                }
                            },
                            {
                                "text": prompt
                            }
                        ]
                    }
                ]
            }
            
            headers = {"Content-Type": "application/json"}
            print("Requesting transcription & translation via REST...")
            
            # Retry loop for 503 temporary demand spikes
            gen_text = ""
            success = False
            for attempt in range(4):
                async with session.post(generate_url, headers=headers, json=payload) as resp:
                    gen_text = await resp.text()
                    if resp.status == 200:
                        success = True
                        break
                    elif resp.status == 503 and attempt < 3:
                        print(f"Gemini 3.5 returned 503 (High Demand). Retrying in 3 seconds... (Attempt {attempt+1}/4)")
                        await asyncio.sleep(3)
            
            # Fallback to gemini-flash-latest if gemini-3.5-flash keeps failing with 503
            if not success:
                fallback_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-latest:generateContent?key={clean_key}"
                print("Falling back to gemini-flash-latest...")
                for attempt in range(3):
                    async with session.post(fallback_url, headers=headers, json=payload) as resp:
                        gen_text = await resp.text()
                        if resp.status == 200:
                            success = True
                            break
                        elif resp.status == 503 and attempt < 2:
                            print(f"Gemini latest returned 503. Retrying in 3 seconds... (Attempt {attempt+1}/3)")
                            await asyncio.sleep(3)
                            
            if not success:
                raise Exception(f"Content generation failed after retries: {gen_text}")
                
            gen_json = json.loads(gen_text)
            srt_text = gen_json["candidates"][0]["content"]["parts"][0]["text"]
            
            # Clean markdown code blocks if any
            if srt_text.strip().startswith("```"):
                lines = srt_text.strip().split("\n")
                if lines[0].startswith("```"):
                    lines = lines[1:]
                if lines[-1].startswith("```"):
                    lines = lines[:-1]
                srt_text = "\n".join(lines)
            return srt_text.strip()
                
        finally:
            # 5. Delete file to clean up
            delete_url = f"https://generativelanguage.googleapis.com/v1beta/{file_name}?key={clean_key}"
            try:
                print("Cleaning up file from Gemini API storage via REST...")
                async with session.delete(delete_url) as resp:
                    pass
            except Exception as e:
                print(f"Failed to delete file from Gemini storage: {e}")

async def main():
    api_key = "AQ.Ab8RN6KM9y3OByKrgeboCU3jD5Wf5Zlxy-CW7_QEzBU7uYhF5g"
    video_path = "temp_files/1043240083_input.mp4"
    mp3_path = "temp_files/1043240083_original_bgm_test.mp3"
    
    if not os.path.exists(video_path):
        print(f"Error: {video_path} does not exist!")
        return
        
    if not os.path.exists(mp3_path):
        print("Extracting audio from video using FFmpeg...")
        cmd = [
            "ffmpeg", "-y",
            "-i", video_path,
            "-vn",
            "-acodec", "libmp3lame",
            "-qscale:a", "4",
            mp3_path
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        print("Audio extraction complete.")
        
    print("Running transcription via REST API...")
    try:
        srt_text = await transcribe_audio_to_srt(mp3_path, api_key)
        print("TRANSCRIPTION SUCCESS! First 300 characters:")
        print(srt_text[:300])
    except Exception as e:
        print("TRANSCRIPTION FAILED:")
        print("Exception class:", e.__class__.__name__)
        print("Exception message:", str(e))
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())
