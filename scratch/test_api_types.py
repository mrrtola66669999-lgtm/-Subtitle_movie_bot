import asyncio
from curl_cffi.requests import AsyncSession

async def test_types():
    token = "1043240083:pyajGJSubDI1do5byD7T5477H1o8fB0OKWU"
    md5 = "5fb0f033a576f934fe9b642e00a59a5f"
    types = [
        "qr", "generate_qr", "check_md5", "qr_image", "image", "download_qr",
        "show_qr", "get_qr", "view", "qr_code", "checkout", "bill", "invoice"
    ]
    headers = {"Authorization": f"Bearer {token}"}
    async with AsyncSession() as session:
        for t in types:
            url = f"https://www.payment-system.dev/api/v1/?type={t}&md5={md5}&api_token={token}"
            resp = await session.get(url, headers=headers, impersonate="chrome", timeout=10)
            print(f"Type '{t}' -> Status: {resp.status_code}, Length: {len(resp.content)}, Type: {resp.headers.get('Content-Type')}")

asyncio.run(test_types())
