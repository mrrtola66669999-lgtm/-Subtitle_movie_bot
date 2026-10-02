import asyncio
from curl_cffi.requests import AsyncSession

async def test_user_key():
    key = "AQ.Ab8RN6LgN4kOHXfD-NZJ5RFBIuUi_A2Bi4ILy0tUOTJBHv4I3A"
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={key}"
    payload = {
        "contents": [{"parts": [{"text": "Hello, respond with 'OK'"}]}]
    }
    async with AsyncSession() as session:
        r = await session.post(url, json=payload, impersonate="chrome", timeout=10)
        print("Status Code:", r.status_code)
        print("Response:", r.text)

asyncio.run(test_user_key())
