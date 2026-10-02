import asyncio
from curl_cffi.requests import AsyncSession

async def test_modern_models():
    key = "AQ.Ab8RN6LgOgGqpjf7mHddKHtXg_QUmbEMQ_t7flNIXBARV2WESQ"
    models_to_test = [
        "gemini-3.5-flash",
        "gemini-flash-lite-latest",
        "gemini-3.5-flash-lite",
        "gemini-3.7-flash",
        "gemini-3.8-flash"
    ]
    payload = {
        "contents": [{"parts": [{"text": "Hello, respond with 'OK'"}]}]
    }
    headers = {
        "X-goog-api-key": key,
        "Content-Type": "application/json"
    }
    
    async with AsyncSession() as session:
        for m in models_to_test:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent"
            try:
                r = await session.post(url, headers=headers, json=payload, impersonate="chrome", timeout=10)
                print(f"Model ({m}) -> Status: {r.status_code}, Body: {r.text[:120]}")
            except Exception as e:
                print(f"Model ({m}) error:", e)

asyncio.run(test_modern_models())
