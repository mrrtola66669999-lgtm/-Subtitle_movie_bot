import asyncio
from curl_cffi.requests import AsyncSession

async def test_models():
    key = "AQ.Ab8RN6LgOgGqpjf7mHddKHtXg_QUmbEMQ_t7flNIXBARV2WESQ"
    models = [
        "gemini-2.5-flash",
        "gemini-2.0-flash",
        "gemini-1.5-flash",
        "gemini-flash-latest"
    ]
    payload = {
        "contents": [{"parts": [{"text": "Hello, respond with 'OK'"}]}]
    }
    headers = {
        "X-goog-api-key": key,
        "Content-Type": "application/json"
    }
    
    async with AsyncSession() as session:
        for m in models:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent"
            try:
                r = await session.post(url, headers=headers, json=payload, impersonate="chrome", timeout=10)
                print(f"Model ({m}) -> Status: {r.status_code}, Body: {r.text[:120]}")
            except Exception as e:
                print(f"Model ({m}) error:", e)

asyncio.run(test_models())
