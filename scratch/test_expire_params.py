import asyncio
from curl_cffi.requests import AsyncSession

async def test_expire_params():
    token = "1043240083:pyajGJSubDI1do5byD7T5477H1o8fB0OKWU"
    test_params = [
        "expire_minutes=15",
        "expire_time=15",
        "expired_time=15",
        "duration=15",
        "timeout=15",
        "minute=15",
        "minutes=15"
    ]
    async with AsyncSession() as session:
        for p in test_params:
            gen_url = f"https://www.payment-system.dev/api/v1/?type=generate_qr&api_token={token}&amount=1.00&{p}"
            resp = await session.get(gen_url, impersonate="chrome", timeout=10)
            data = resp.json()
            if data.get("status") == "success" and data.get("data"):
                exp = data["data"][0].get("expire_date")
                print(f"Param '{p}' -> expire_date: {exp}")

asyncio.run(test_expire_params())
