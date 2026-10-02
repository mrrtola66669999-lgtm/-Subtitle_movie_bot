import asyncio
from curl_cffi.requests import AsyncSession

async def check_md5_test():
    md5 = "a4ee2f67d721707921bfe51439650c60"
    api_url = f"https://www.payment-system.dev/api/v1/?type=check_md5&api_token=1043240083:pyajGJSubDI1do5byD7T5477H1o8fB0OKWU&md5={md5}"
    async with AsyncSession() as session:
        response = await session.get(api_url, impersonate="chrome", timeout=10)
        with open("scratch/md5_response.json", "w", encoding="utf-8") as f:
            f.write(response.text)
        print("Written response, status code:", response.status_code)

asyncio.run(check_md5_test())
