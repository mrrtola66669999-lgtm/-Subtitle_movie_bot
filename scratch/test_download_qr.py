import asyncio
from curl_cffi.requests import AsyncSession

async def test_download_qr():
    img_url = "https://www.payment-system.dev/api/v1/qr/5fb0f033a576f934fe9b642e00a59a5f.png"
    async with AsyncSession() as session:
        resp = await session.get(img_url, impersonate="chrome", timeout=10)
        print("Image Download Status:", resp.status_code)
        print("Image Bytes Length:", len(resp.content))
        with open("scratch/test_qr.png", "wb") as f:
            f.write(resp.content)
        print("Saved scratch/test_qr.png successfully.")

asyncio.run(test_download_qr())
