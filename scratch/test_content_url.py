import asyncio
import re
import json
from curl_cffi.requests import AsyncSession

async def test_content_url():
    content_url = "https://www.tiktok.com/api/video/?itemId=7669619720978517249&sign=c701720b22d963514464a74a0e58ce68"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Referer": "https://www.tiktok.com/",
    }
    async with AsyncSession() as session:
        r = await session.get(content_url, headers=headers, impersonate="chrome", timeout=15)
        print("Content URL download status:", r.status_code)
        print("Content Type:", r.headers.get("Content-Type"))
        print("Content Length:", len(r.content))
        with open("scratch/downloaded_tiktok.mp4", "wb") as f:
            f.write(r.content)
        print("Saved scratch/downloaded_tiktok.mp4 successfully!")

asyncio.run(test_content_url())
