import asyncio
from curl_cffi.requests import AsyncSession

async def test_api():
    api_url = "https://www.payment-system.dev/api/v1/?type=generate_qr&api_token=1043240083:pyajGJSubDI1do5byD7T5477H1o8fB0OKWU&amount=1.00"
    try:
        async with AsyncSession() as s:
            resp = await s.get(api_url, impersonate="chrome", timeout=10)
            print(f"Status: {resp.status_code}")
            print(f"Content: {resp.text[:500]}")
    except Exception as e:
        print(f"Error: {e}")

asyncio.run(test_api())
