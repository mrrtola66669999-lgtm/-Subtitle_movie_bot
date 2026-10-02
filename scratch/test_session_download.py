import asyncio
import re
import json
from curl_cffi.requests import AsyncSession

async def test_session_download():
    page_url = "https://www.tiktok.com/@skybridgetv_brfree_2/video/7669619720978517249"
    async with AsyncSession() as session:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Sec-Ch-Ua": '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
            "Sec-Ch-Ua-Mobile": "?0",
            "Sec-Ch-Ua-Platform": '"Windows"',
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Sec-Fetch-User": "?1",
        }
        r = await session.get(page_url, headers=headers, impersonate="chrome", timeout=15)
        print("Page fetch status:", r.status_code)
        print("Session Cookies:", session.cookies.get_dict())
        
        # Look for video URLs in page
        # 1. VideoObject JSON-LD
        match_vo = re.search(r'<script type="application/ld\+json" id="VideoObject">({.*?})</script>', r.text)
        if match_vo:
            vo_data = json.loads(match_vo.group(1))
            c_url = vo_data.get("contentUrl")
            print("Found contentUrl in VideoObject:", c_url)
            if c_url:
                v_headers = {
                    "Referer": page_url,
                    "Range": "bytes=0-",
                }
                v_resp = await session.get(c_url, headers=v_headers, impersonate="chrome", timeout=20)
                print("Video download with session cookies:", v_resp.status_code, "Length:", len(v_resp.content))
                if v_resp.status_code in [200, 206] and len(v_resp.content) > 10000:
                    with open("scratch/session_tiktok.mp4", "wb") as f:
                        f.write(v_resp.content)
                    print("SUCCESS! Saved scratch/session_tiktok.mp4, size:", len(v_resp.content))
                    return

asyncio.run(test_session_download())
