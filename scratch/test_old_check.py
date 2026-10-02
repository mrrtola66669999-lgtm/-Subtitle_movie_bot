import asyncio
from curl_cffi.requests import AsyncSession

async def check_old_test():
    token = "1043240083:pyajGJSubDI1do5byD7T5477H1o8fB0OKWU"
    md5 = "5fb0f033a576f934fe9b642e00a59a5f"
    check_url = f"https://www.payment-system.dev/api/v1/?type=check_md5&api_token={token}&md5={md5}"
    async with AsyncSession() as session:
        resp = await session.get(check_url, impersonate="chrome", timeout=10)
        print("Status code:", resp.status_code)
        with open("scratch/old_check_result.json", "w", encoding="utf-8") as f:
            f.write(resp.text)
        print("Done")

asyncio.run(check_old_test())
