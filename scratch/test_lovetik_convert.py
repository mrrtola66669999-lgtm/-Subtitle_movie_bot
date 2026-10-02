import asyncio
import json
from curl_cffi.requests import AsyncSession

async def test_convert():
    async with AsyncSession() as session:
        r = await session.post("https://lovetik.com/api/ajax/convert", data={"c_vid": "7669619720978517249"}, impersonate="chrome", timeout=10)
        print("Convert Status:", r.status_code)
        print(r.text)

asyncio.run(test_convert())
