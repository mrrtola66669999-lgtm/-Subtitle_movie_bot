import asyncio
from curl_cffi.requests import AsyncSession

async def test_qr_flow():
    token = "1043240083:pyajGJSubDI1do5byD7T5477H1o8fB0OKWU"
    gen_url = f"https://www.payment-system.dev/api/v1/?type=generate_qr&api_token={token}&amount=1.00"
    async with AsyncSession() as session:
        resp = await session.get(gen_url, impersonate="chrome", timeout=10)
        data = resp.json()
        if data.get("status") == "success" and data.get("data"):
            md5 = data["data"][0]["md5"]
            # Immediately check MD5
            check_url = f"https://www.payment-system.dev/api/v1/?type=check_md5&api_token={token}&md5={md5}"
            check_resp = await session.get(check_url, impersonate="chrome", timeout=10)
            with open("scratch/new_qr_check.json", "w", encoding="utf-8") as f:
                f.write(check_resp.text)
            print("Successfully written check response.")

asyncio.run(test_qr_flow())
