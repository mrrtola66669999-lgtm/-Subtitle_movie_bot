import asyncio
import json
from curl_cffi.requests import AsyncSession

async def test_tiktok_official_api():
    video_id = "7669619720978517249"
    urls = [
        f"https://api16-normal-c-useast1a.tiktokv.com/aweme/v1/feed/?aweme_id={video_id}",
        f"https://api22-normal-c-useast1a.tiktokv.com/aweme/v1/feed/?aweme_id={video_id}",
        f"https://api16-core-c-useast1a.tiktokv.com/aweme/v1/feed/?aweme_id={video_id}",
        f"https://api-t.tiktok.com/aweme/v1/feed/?aweme_id={video_id}",
        f"https://api.tiklydown.eu.org/api/download?url=https://www.tiktok.com/@user/video/{video_id}",
    ]
    headers = {
        "User-Agent": "com.zhiliaoapp.musically/2022600030 (Linux; U; Android 7.1.2; es_ES; SM-G988N; Build/NRD90M;tt-ok/3.12.13.1)",
        "Accept": "application/json"
    }
    async with AsyncSession() as session:
        for u in urls:
            try:
                r = await session.get(u, headers=headers, impersonate="chrome", timeout=10)
                print(f"URL: {u} -> Status: {r.status_code}, Length: {len(r.text)}")
                if r.status_code == 200:
                    data = r.json()
                    aweme_list = data.get("aweme_list")
                    if aweme_list:
                        aweme = aweme_list[0]
                        v = aweme.get("video", {})
                        play_addr = v.get("play_addr", {}).get("url_list", [])
                        download_addr = v.get("download_addr", {}).get("url_list", [])
                        print("FOUND PLAY ADDR:", len(play_addr), play_addr[:2])
                        print("FOUND DOWNLOAD ADDR:", len(download_addr), download_addr[:2])
                    elif data.get("video"):
                        print("Tiklydown video:", data.get("video"))
            except Exception as e:
                print(f"Error on {u}: {e}")

asyncio.run(test_tiktok_official_api())
