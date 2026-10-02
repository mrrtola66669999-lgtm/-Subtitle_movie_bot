import asyncio
from curl_cffi.requests import AsyncSession

async def test_new_key():
    key = "AQ.Ab8RN6LgOgGqpjf7mHddKHtXg_QUmbEMQ_t7fINIXBARV2WESQ"
    url_with_key = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={key}"
    payload = {"contents": [{"parts": [{"text": "Hello, respond with 'OK'"}]}]}
    
    async with AsyncSession() as session:
        # Method 1: Query param ?key=
        try:
            r1 = await session.post(url_with_key, json=payload, impersonate="chrome", timeout=10)
            print("Method 1 (?key=) -> Status:", r1.status_code, "Body:", r1.text[:200])
        except Exception as e:
            print("Method 1 err:", e)

asyncio.run(test_new_key())
