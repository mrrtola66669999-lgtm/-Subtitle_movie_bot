import asyncio
from curl_cffi.requests import AsyncSession

async def test_resolved_tiktok():
    short_url = "https://vt.tiktok.com/ZSVobskyN/"
    async with AsyncSession() as session:
        # Resolve redirect
        r = await session.get(short_url, impersonate="chrome", allow_redirects=True, timeout=10)
        full_url = r.url
        print("Resolved Full URL:", full_url)
        
        # Test TikWM
        tikwm_url = f"https://www.tikwm.com/api/?url={full_url}"
        t_resp = await session.get(tikwm_url, impersonate="chrome", timeout=10)
        t_data = t_resp.json()
        print("TikWM code with full url:", t_data.get("code"))
        if t_data.get("data"):
            print("TikWM Play URL:", t_data["data"].get("play"))
            
        # Test SSSTik / other scrapers
        # Test TikWM with hd=1
        tikwm_hd = f"https://www.tikwm.com/api/?url={full_url}&hd=1"
        hd_resp = await session.get(tikwm_hd, impersonate="chrome", timeout=10)
        hd_data = hd_resp.json()
        if hd_data.get("data"):
            print("TikWM HD Play URL:", hd_data["data"].get("hdplay") or hd_data["data"].get("play"))

asyncio.run(test_resolved_tiktok())
