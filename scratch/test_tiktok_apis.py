import asyncio
import json
from curl_cffi.requests import AsyncSession

async def test_apis():
    url = "https://www.tiktok.com/@skybridgetv_brfree_2/video/7669619720978517249"
    
    # 1. Cobalt API instances
    cobalt_instances = [
        "https://api.cobalt.tools/api/json",
        "https://co.wuk.sh/api/json",
        "https://cobalt.api.sc/api/json",
        "https://cobalt.canine.tools/api/json"
    ]
    async with AsyncSession() as session:
        for c in cobalt_instances:
            try:
                headers = {"Accept": "application/json", "Content-Type": "application/json"}
                r = await session.post(c, json={"url": url}, headers=headers, impersonate="chrome", timeout=10)
                print(f"Cobalt ({c}) -> Status: {r.status_code}, Body: {r.text[:200]}")
            except Exception as e:
                print(f"Cobalt ({c}) error:", e)

    # 2. Tiklydown & other public APIs
    public_apis = [
        f"https://api.tiklydown.eu.org/api/download?url={url}",
        f"https://tikwm.com/api/?url={url}",
        f"https://api.douyin.wtf/api/tiktok/info?url={url}",
    ]
    async with AsyncSession() as session:
        for p in public_apis:
            try:
                r = await session.get(p, impersonate="chrome", timeout=10)
                print(f"API ({p[:40]}) -> Status: {r.status_code}, Body: {r.text[:200]}")
            except Exception as e:
                print(f"API ({p[:40]}) error:", e)

asyncio.run(test_apis())
