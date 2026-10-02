import asyncio
from curl_cffi.requests import AsyncSession

async def test_auth_headers():
    token = "1043240083:pyajGJSubDI1do5byD7T5477H1o8fB0OKWU"
    img_url = "https://www.payment-system.dev/api/v1/qr/5fb0f033a576f934fe9b642e00a59a5f.png"
    headers_list = [
        {"Authorization": f"Bearer {token}"},
        {"x-api-key": token},
        {"api-token": token},
        {"token": token},
        {"Authorization": token}
    ]
    async with AsyncSession() as session:
        for h in headers_list:
            resp = await session.get(img_url, headers=h, impersonate="chrome", timeout=10)
            print(f"Header: {h} -> Status: {resp.status_code}, Length: {len(resp.content)}")

asyncio.run(test_auth_headers())
