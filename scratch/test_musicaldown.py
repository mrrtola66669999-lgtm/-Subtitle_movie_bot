import asyncio
import re
from curl_cffi.requests import AsyncSession

async def test_musicaldown():
    url = "https://vt.tiktok.com/ZSVobskyN/"
    async with AsyncSession() as session:
        # Step 1: GET homepage to get token/session
        r1 = await session.get("https://musicaldown.com/en", impersonate="chrome", timeout=10)
        # Find form action and input names
        input_names = re.findall(r'name="([^"]+)"', r1.text)
        print("Musicaldown input names:", input_names)
        
        # Extract the dynamic input name that takes the URL
        url_input_name = None
        for name in input_names:
            if "url" in name.lower() or len(name) > 10:
                url_input_name = name
                break
        if not url_input_name:
            url_input_name = input_names[0] if input_names else "url"
            
        token_match = re.search(r'name="token" value="([^"]+)"', r1.text) or re.search(r'name="_token" value="([^"]+)"', r1.text)
        token = token_match.group(1) if token_match else ""
        
        post_data = {url_input_name: url}
        if token:
            post_data["token"] = token
            
        r2 = await session.post("https://musicaldown.com/download", data=post_data, headers={"Referer": "https://musicaldown.com/en"}, impersonate="chrome", timeout=15)
        print("Download page status:", r2.status_code)
        
        # Look for video download link
        video_links = re.findall(r'href="([^"]+)" class="btn[^"]*preview', r2.text) or re.findall(r'href="(https://[^"]+)"', r2.text)
        valid_links = [l for l in video_links if "tikcdn" in l or "download" in l or "muscdn" in l or "musicaldown" in l or ".mp4" in l]
        print("Found video links:", len(valid_links), valid_links[:3])

asyncio.run(test_musicaldown())
