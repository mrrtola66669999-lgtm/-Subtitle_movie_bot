import asyncio
from curl_cffi.requests import AsyncSession

async def list_models():
    key = "AQ.Ab8RN6LgOgGqpjf7mHddKHtXg_QUmbEMQ_t7flNIXBARV2WESQ"
    url = "https://generativelanguage.googleapis.com/v1beta/models"
    headers = {"X-goog-api-key": key}
    async with AsyncSession() as session:
        r = await session.get(url, headers=headers, impersonate="chrome", timeout=10)
        print("Status:", r.status_code)
        models_data = r.json()
        print("Available models:")
        for m in models_data.get("models", []):
            name = m.get("name")
            supported_methods = m.get("supportedGenerationMethods", [])
            if "generateContent" in supported_methods:
                print(f" - {name}")

asyncio.run(list_models())
