import asyncio
from curl_cffi.requests import AsyncSession

async def print_page():
    url = "https://www.tiktok.com/@skybridgetv_brfree_2/video/7669619720978517249"
    async with AsyncSession() as session:
        r = await session.get(url, impersonate="chrome", timeout=10)
        print(r.text)

asyncio.run(print_page())
