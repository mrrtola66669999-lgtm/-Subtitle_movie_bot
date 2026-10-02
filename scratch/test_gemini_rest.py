import asyncio
import aiohttp
import os
import json
import time

async def main():
    api_key = "AQ.Ab8RN6KM9y3OByKrgeboCU3jD5Wf5Zlxy-CW7_QEzBU7uYhF5g"
    video_path = "temp_files/1043240083_input.mp4"
    
    if not os.path.exists(video_path):
        print(f"Error: {video_path} does not exist!")
        return
            
    file_size = os.path.getsize(video_path)
    print(f"Testing direct REST API upload of real MP4 file (File size: {file_size} bytes)...")
    
    with open(video_path, 'rb') as f:
        file_bytes = f.read()
        
    start_url = f"https://generativelanguage.googleapis.com/upload/v1beta/files?key={api_key.strip()}"
    
    start_headers = {
        "X-Goog-Upload-Protocol": "resumable",
        "X-Goog-Upload-Command": "start",
        "X-Goog-Upload-Header-Content-Length": str(file_size),
        "X-Goog-Upload-Header-Content-Type": "video/mp4",
        "Content-Type": "application/json"
    }
    
    metadata = {
        "file": {
            "display_name": "video_test"
        }
    }
    
    async with aiohttp.ClientSession() as session:
        # Step 1: Start Resumable Upload
        async with session.post(start_url, headers=start_headers, json=metadata) as resp:
            if resp.status != 200:
                print("START RESPONSE:", await resp.text())
                return
            upload_url = resp.headers.get("x-goog-upload-url")
            
        # Step 2: Upload Bytes
        upload_headers = {
            "Content-Length": str(file_size),
            "X-Goog-Upload-Offset": "0",
            "X-Goog-Upload-Command": "upload, finalize"
        }
        
        async with session.post(upload_url, headers=upload_headers, data=file_bytes) as resp:
            if resp.status not in (200, 201):
                print("UPLOAD RESPONSE:", await resp.text())
                return
            res_json = json.loads(await resp.text())
            file_uri = res_json["file"]["uri"]
            file_name = res_json["file"]["name"]
            print("File uploaded successfully, Name:", file_name)
            
        # Step 2.5: Poll file state until ACTIVE
        get_url = f"https://generativelanguage.googleapis.com/v1beta/{file_name}?key={api_key.strip()}"
        print("Waiting for file to be processed and become ACTIVE...")
        for attempt in range(15):
            async with session.get(get_url) as resp:
                if resp.status == 200:
                    status_json = json.loads(await resp.text())
                    state = status_json.get("state")
                    print(f"Attempt {attempt+1}: State is {state}")
                    if state == "ACTIVE":
                        break
                    elif state == "FAILED":
                        print("File processing failed!")
                        return
                else:
                    print("Error checking status:", await resp.text())
            await asyncio.sleep(2)
            
        # Step 3: Call generateContent
        generate_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash:generateContent?key={api_key.strip()}"
        prompt = "Provide a brief description of this video."
        
        payload = {
            "contents": [
                {
                    "parts": [
                        {
                            "fileData": {
                                "mimeType": "video/mp4",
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
        
        headers = {
            "Content-Type": "application/json"
        }
        
        print("Requesting content generation...")
        async with session.post(generate_url, headers=headers, json=payload) as resp:
            print("GENERATE STATUS:", resp.status)
            gen_text = await resp.text()
            print("GENERATE RESPONSE:")
            try:
                gen_json = json.loads(gen_text)
                print(gen_json["candidates"][0]["content"]["parts"][0]["text"])
            except Exception:
                print(gen_text)
            
        # Step 4: Delete file to clean up
        delete_url = f"https://generativelanguage.googleapis.com/v1beta/{file_name}?key={api_key.strip()}"
        async with session.delete(delete_url) as resp:
            print("DELETE STATUS:", resp.status)

asyncio.run(main())
