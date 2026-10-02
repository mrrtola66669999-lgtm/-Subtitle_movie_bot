import asyncio
import json
from curl_cffi.requests import AsyncSession

async def test_tikwm():
    url = "https://vt.tiktok.com/ZSVobskyN/"
    api_url = f"https://www.tikwm.com/api/?url={url}"
    async with AsyncSession() as session:
        resp = await session.get(api_url, impersonate="chrome", timeout=10)
        print("TikWM status:", resp.status_code)
        data = resp.json()
        print("TikWM code:", data.get("code"))
        print("TikWM msg:", data.get("msg"))
        if data.get("data"):
            d = data["data"]
            print("Title:", d.get("title"))
            print("Play URL (No watermark):", d.get("play"))
            print("HD Play URL:", d.get("hdplay"))
            print("Music URL:", d.get("music"))

asyncio.run(test_tikwm())
