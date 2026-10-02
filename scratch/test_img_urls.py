import asyncio
from curl_cffi.requests import AsyncSession

async def test_img_urls():
    md5 = "5fb0f033a576f934fe9b642e00a59a5f"
    token = "1043240083:pyajGJSubDI1do5byD7T5477H1o8fB0OKWU"
    urls = [
        f"https://www.payment-system.dev/api/v3/qr/{md5}.png",
        f"https://www.payment-system.dev/api/v2/qr/{md5}.png",
        f"https://www.payment-system.dev/api/v1/qr/{md5}.png",
        f"https://www.payment-system.dev/api/v3/qr/{md5}",
        f"https://www.payment-system.dev/api/v1/?type=qr&md5={md5}&api_token={token}",
        f"https://www.payment-system.dev/api/v1/?type=get_qr&md5={md5}&api_token={token}",
        f"https://www.payment-system.dev/api/v1/?type=qr_code&md5={md5}&api_token={token}",
        f"https://www.payment-system.dev/api/v1/?type=view_qr&md5={md5}&api_token={token}",
    ]
    async with AsyncSession() as session:
        for u in urls:
            resp = await session.get(u, impersonate="chrome", timeout=10)
            ct = resp.headers.get("Content-Type", "")
            print(f"URL: {u} -> Status: {resp.status_code}, Length: {len(resp.content)}, Type: {ct}")

asyncio.run(test_img_urls())
