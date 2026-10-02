import asyncio
import re
import json
from curl_cffi.requests import AsyncSession

async def inspect_tiktok_page():
    url = "https://www.tiktok.com/@skybridgetv_brfree_2/video/7669619720978517249"
    async with AsyncSession() as session:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept-Language": "en-US,en;q=0.9",
        }
        r = await session.get(url, headers=headers, impersonate="chrome", timeout=15)
        print("TikTok page status:", r.status_code)
        print("Page HTML length:", len(r.text))
        
        # Look for universal data or SIGI_STATE or __UNIVERSAL_DATA_FOR_REHYDRATION__
        match = re.search(r'<script id="__UNIVERSAL_DATA_FOR_REHYDRATION__" type="application/json">({.*?})</script>', r.text)
        if match:
            print("Found __UNIVERSAL_DATA_FOR_REHYDRATION__!")
            try:
                data = json.loads(match.group(1))
                default_scope = data.get("__DEFAULT_SCOPE__", {})
                detail = default_scope.get("webapp.video-detail", {})
                item = detail.get("itemInfo", {}).get("itemStruct", {})
                video = item.get("video", {})
                print("Video playAddr:", video.get("playAddr") or video.get("downloadAddr"))
            except Exception as e:
                print("JSON parsing error:", e)
        else:
            # Check SIGI_STATE
            match_sigi = re.search(r'<script id="SIGI_STATE" type="application/json">({.*?})</script>', r.text)
            if match_sigi:
                print("Found SIGI_STATE!")
            else:
                # Check for any playAddr in html
                play_matches = re.findall(r'"playAddr":"(https:[^"]+)"', r.text)
                print("playAddr regex matches:", len(play_matches))
                if play_matches:
                    print("Direct URL sample:", play_matches[0].encode().decode('unicode_escape'))

asyncio.run(inspect_tiktok_page())
