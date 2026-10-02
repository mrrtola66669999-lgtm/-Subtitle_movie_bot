import asyncio
import subprocess
import yt_dlp
from curl_cffi.requests import AsyncSession

async def test_tiktok():
    url = "https://vt.tiktok.com/ZSVobskyN/"
    print("Testing TikTok URL:", url)
    
    # 1. Test curl_cffi redirect resolution
    async with AsyncSession() as session:
        try:
            r = await session.get(url, impersonate="chrome", allow_redirects=True, timeout=10)
            print("Redirect URL:", r.url)
            print("Status Code:", r.status_code)
        except Exception as e:
            print("curl_cffi error:", e)
            
    # 2. Test yt-dlp
    ydl_opts = {
        'format': 'best',
        'quiet': False,
        'no_warnings': False,
    }
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            print("yt-dlp title:", info.get('title'))
            print("yt-dlp direct url found:", bool(info.get('url')))
    except Exception as e:
        print("yt-dlp error:", e)

asyncio.run(test_tiktok())
