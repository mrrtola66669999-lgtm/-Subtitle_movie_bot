import asyncio
from curl_cffi.requests import AsyncSession

async def test_aq_key_auth():
    key = "AQ.Ab8RN6LgN4kOHXfD-NZJ5RFBIuUi_A2Bi4ILy0tUOTJBHv4I3A"
    url_no_key = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
    url_with_key = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={key}"
    payload = {"contents": [{"parts": [{"text": "Hello, respond with 'OK'"}]}]}
    
    async with AsyncSession() as session:
        # Method 1: Header x-goog-api-key
        try:
            r1 = await session.post(url_no_key, headers={"x-goog-api-key": key}, json=payload, impersonate="chrome", timeout=10)
            print("Method 1 (x-goog-api-key header) -> Status:", r1.status_code, "Body:", r1.text[:150])
        except Exception as e:
            print("Method 1 err:", e)
            
        # Method 2: Header Authorization: Bearer AQ...
        try:
            r2 = await session.post(url_no_key, headers={"Authorization": f"Bearer {key}"}, json=payload, impersonate="chrome", timeout=10)
            print("Method 2 (Authorization: Bearer header) -> Status:", r2.status_code, "Body:", r2.text[:150])
        except Exception as e:
            print("Method 2 err:", e)
            
        # Method 3: Header X-Goog-Api-Client + Authorization
        try:
            r3 = await session.post(url_no_key, headers={"Authorization": f"Bearer {key}", "X-Goog-Api-Client": "genai-js/0.1.1"}, json=payload, impersonate="chrome", timeout=10)
            print("Method 3 (Bearer + client) -> Status:", r3.status_code, "Body:", r3.text[:150])
        except Exception as e:
            print("Method 3 err:", e)

asyncio.run(test_aq_key_auth())
