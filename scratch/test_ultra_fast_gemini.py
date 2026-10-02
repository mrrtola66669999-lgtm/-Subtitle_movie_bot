import asyncio
import os
import aiohttp
import json
import time

async def test_fast_gemini():
    key = "AQ.Ab8RN6LgOgGqpjf7mHddKHtXg_QUmbEMQ_t7flNIXBARV2WESQ"
    mp3_path = "scratch/test_audio_fast.mp3"
    
    # Create 30-sec test speech audio at 32k mono
    os.system(f'ffmpeg -y -f lavfi -i "sine=frequency=1000:duration=10" -ar 16000 -ac 1 -b:a 32k "{mp3_path}"')
    
    t0 = time.time()
    file_size = os.path.getsize(mp3_path)
    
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
        async with session.post(start_url, headers=start_headers, json=metadata) as resp:
            upload_url = resp.headers.get("x-goog-upload-url")
            
        with open(mp3_path, "rb") as f:
            file_bytes = f.read()
            
        upload_headers = {
            "X-goog-api-key": key,
            "Content-Length": str(file_size),
            "X-Goog-Upload-Offset": "0",
            "X-Goog-Upload-Command": "upload, finalize"
        }
        async with session.post(upload_url, headers=upload_headers, data=file_bytes) as resp:
            res_json = json.loads(await resp.text())
            file_uri = res_json["file"]["uri"]
            file_name = res_json["file"]["name"]
            
        # Poll state
        get_url = f"https://generativelanguage.googleapis.com/v1beta/{file_name}"
        async with session.get(get_url, headers={"X-goog-api-key": key}) as resp:
            pass
            
        # Generate content with thinkingBudget = 0 for INSTANT generation
        gen_url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-latest:generateContent"
        payload = {
            "contents": [
                {
                    "parts": [
                        {"fileData": {"mimeType": "audio/mp3", "fileUri": file_uri}},
                        {"text": "Is there any speech? Reply in 3 words."}
                    ]
                }
            ],
            "generationConfig": {
                "thinkingConfig": {
                    "thinkingBudget": 0
                },
                "temperature": 0.2
            }
        }
        async with session.post(gen_url, headers={"X-goog-api-key": key, "Content-Type": "application/json"}, json=payload) as resp:
            gen_text = await resp.text()
            gen_json = json.loads(gen_text)
            print("Response:", gen_json["candidates"][0]["content"]["parts"][0]["text"])
            
    t1 = time.time()
    print(f"TOTAL TIME: {t1 - t0:.2f} seconds!")

asyncio.run(test_fast_gemini())
