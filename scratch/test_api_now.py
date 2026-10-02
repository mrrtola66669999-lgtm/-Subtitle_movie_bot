import asyncio
from curl_cffi.requests import AsyncSession

async def test_api():
    price = 1.00
    api_url = f"https://www.payment-system.dev/api/v1/?type=generate_qr&api_token=1043240083:pyajGJSubDI1do5byD7T5477H1o8fB0OKWU&amount={price:.2f}"
    print("Testing API URL:", api_url)
    async with AsyncSession() as session:
        try:
            r = await session.get(api_url, impersonate="chrome", timeout=10)
            print("Status Code:", r.status_code)
            print("Response:", r.text)
        except Exception as e:
            print("Error calling payment-system.dev:", e)

asyncio.run(test_api())
