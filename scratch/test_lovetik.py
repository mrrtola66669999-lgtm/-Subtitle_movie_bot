import asyncio
import json
from curl_cffi.requests import AsyncSession

async def test_lovetik():
    url = "https://vt.tiktok.com/ZSVobskyN/"
    async with AsyncSession() as session:
        r = await session.post("https://lovetik.com/api/ajax/search", data={"query": url}, impersonate="chrome", timeout=10)
        print(json.dumps(r.json(), indent=2))

asyncio.run(test_lovetik())
