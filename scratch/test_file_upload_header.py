import asyncio
import os
import aiohttp
import json

async def test_file_upload_with_header():
    key = "AQ.Ab8RN6LgOgGqpjf7mHddKHtXg_QUmbEMQ_t7flNIXBARV2WESQ"
    mp3_path = "scratch/test_audio.mp3"
    
    # Create a small test MP3 if not exists
    if not os.path.exists(mp3_path):
        os.system(f'ffmpeg -y -f lavfi -i "anoisesrc=d=3:c=pink:r=44100:a=0.1" "{mp3_path}"')
        
    file_size = os.path.getsize(mp3_path)
    
    # Step 1: Start Resumable Upload with Header X-goog-api-key
    start_url = "https://generativelanguage.googleapis.com/upload/v1beta/files"
    start_headers = {
        "X-goog-api-key": key,
        "X-Goog-Upload-Protocol": "resumable",
        "X-Goog-Upload-Command": "start",
        "X-Goog-Upload-Header-Content-Length": str(file_size),
        "X-Goog-Upload-Header-Content-Type": "audio/mp3",
        "Content-Type": "application/json"
    }
    metadata = {"file": {"display_name": "test_audio"}}
    
    async with aiohttp.ClientSession() as session:
        print("Starting upload session...")
        async with session.post(start_url, headers=start_headers, json=metadata) as resp:
            print("Start Upload Status:", resp.status)
            upload_url = resp.headers.get("x-goog-upload-url")
            print("Upload URL:", upload_url)
            
        with open(mp3_path, "rb") as f:
            file_bytes = f.read()
            
        upload_headers = {
            "X-goog-api-key": key,
            "Content-Length": str(file_size),
            "X-Goog-Upload-Offset": "0",
            "X-Goog-Upload-Command": "upload, finalize"
        }
        async with session.post(upload_url, headers=upload_headers, data=file_bytes) as resp:
            print("Byte Upload Status:", resp.status)
            res_json = json.loads(await resp.text())
            file_uri = res_json["file"]["uri"]
            file_name = res_json["file"]["name"]
            print("Uploaded File URI:", file_uri)
            print("Uploaded File Name:", file_name)
            
        # Step 3: Poll File
        get_url = f"https://generativelanguage.googleapis.com/v1beta/{file_name}"
        async with session.get(get_url, headers={"X-goog-api-key": key}) as resp:
            print("Poll Status:", resp.status)
            poll_json = json.loads(await resp.text())
            print("Poll State:", poll_json.get("state"))
            
        # Step 4: Generate Content
        gen_url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
        payload = {
            "contents": [
                {
                    "parts": [
                        {"fileData": {"mimeType": "audio/mp3", "fileUri": file_uri}},
                        {"text": "Is there any speech in this audio? Answer in one sentence."}
                    ]
                }
            ]
        }
        async with session.post(gen_url, headers={"X-goog-api-key": key, "Content-Type": "application/json"}, json=payload) as resp:
            print("Generate Content Status:", resp.status)
            gen_json = json.loads(await resp.text())
            print("Generated Text:", gen_json["candidates"][0]["content"]["parts"][0]["text"])

asyncio.run(test_file_upload_with_header())
