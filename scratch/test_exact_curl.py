import asyncio
from curl_cffi.requests import AsyncSession

async def test_curl_from_user():
    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-latest:generateContent"
    key = "AQ.Ab8RN6LgOgGqpjf7mHddKHtXg_QUmbEMQ_t7flNIXBARV2WESQ"
    headers = {
        "Content-Type": "application/json",
        "X-goog-api-key": key
    }
    payload = {
        "contents": [
            {
                "parts": [
                    {
                        "text": "Explain how AI works in a few words"
                    }
                ]
            }
        ]
    }
    
    async with AsyncSession() as session:
        r = await session.post(url, headers=headers, json=payload, impersonate="chrome", timeout=15)
        print("Status Code:", r.status_code)
        print("Response Text:", r.text)

asyncio.run(test_curl_from_user())
