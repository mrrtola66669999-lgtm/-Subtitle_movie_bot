import asyncio
import re
from curl_cffi.requests import AsyncSession

async def test_tiktok_scrapers():
    url = "https://vt.tiktok.com/ZSVobskyN/"
    
    # 1. Test SSSTik
    try:
        async with AsyncSession() as session:
            # First get tt parameter from ssstik homepage
            r1 = await session.get("https://ssstik.io/en-1", impersonate="chrome", timeout=10)
            tt_match = re.search(r'data-tt="([^"]+)"', r1.text) or re.search(r's_version = "([^"]+)"', r1.text)
            tt = tt_match.group(1) if tt_match else ""
            print("SSSTik tt token:", tt)
            
            post_data = {"id": url, "locale": "en", "tt": tt}
            r2 = await session.post("https://ssstik.io/abc?url=dl", data=post_data, impersonate="chrome", timeout=10)
            print("SSSTik POST status:", r2.status_code)
            # Find download link in HTML
            links = re.findall(r'href="(https://[^"]+)"', r2.text)
            download_links = [l for l in links if "tikcdn.io" in l or "download" in l or "ssstik" in l or "dl" in l]
            print("SSSTik found links:", len(download_links), download_links[:2])
    except Exception as e:
        print("SSSTik error:", e)

    # 2. Test LoLoveTik / TikMate / SnapTik
    try:
        async with AsyncSession() as session:
            r = await session.post("https://lovetik.com/api/ajax/search", data={"query": url}, impersonate="chrome", timeout=10)
            print("LoveTik status:", r.status_code)
            res = r.json()
            if res.get("links"):
                print("LoveTik links:", [l.get("a") for l in res["links"]])
    except Exception as e:
        print("LoveTik error:", e)

asyncio.run(test_tiktok_scrapers())
