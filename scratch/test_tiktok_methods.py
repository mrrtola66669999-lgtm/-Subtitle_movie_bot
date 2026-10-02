import asyncio
import subprocess
import json
from curl_cffi.requests import AsyncSession

async def test_all_tiktok_methods():
    urls = [
        "https://vt.tiktok.com/ZSVobskyN/",
        "https://vt.tiktok.com/ZSVop8Njo/"
    ]
    
    for u in urls:
        print(f"\n================ TESTING: {u} ================")
        
        # Method 1: yt-dlp with android client
        cmd = [
            "python", "-m", "yt_dlp",
            "--extractor-args", "tiktok:api_hostname=api16-normal-c-useast1a.tiktokv.com;app_version=2022600030",
            "-g", u
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        print("yt-dlp android args output:", res.stdout.strip()[:150], "err:", res.stderr.strip()[:150])
        
        # Method 2: Test TikWM with post request (URL encoded)
        async with AsyncSession() as session:
            try:
                r = await session.post("https://www.tikwm.com/api/", data={"url": u, "hd": 1}, impersonate="chrome", timeout=10)
                data = r.json()
                print("TikWM POST code:", data.get("code"), "msg:", data.get("msg"))
                if data.get("data"):
                    print("TikWM SUCCESS! Play:", data["data"].get("play")[:80])
            except Exception as e:
                print("TikWM error:", e)

            # Method 3: Test MusicalDown
            try:
                r_md = await session.post("https://musicaldown.com/download", data={"url": u}, impersonate="chrome", timeout=10)
                print("MusicalDown status:", r_md.status_code, "len:", len(r_md.text))
            except Exception as e:
                print("Musicaldown error:", e)

            # Method 4: Test SnapTik API
            try:
                r_st = await session.get(f"https://snapxcdn.com/api/video?url={u}", impersonate="chrome", timeout=10)
                print("SnapX status:", r_st.status_code, "text:", r_st.text[:100])
            except Exception as e:
                print("SnapX error:", e)

asyncio.run(test_all_tiktok_methods())
