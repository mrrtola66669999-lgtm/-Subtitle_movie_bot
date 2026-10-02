import asyncio
import re
from curl_cffi.requests import AsyncSession

async def print_musicaldown_buttons():
    url = "https://vt.tiktok.com/ZSVobskyN/"
    async with AsyncSession() as session:
        r1 = await session.get("https://musicaldown.com/en", impersonate="chrome", timeout=10)
        # Parse inputs
        inputs = re.findall(r'<input\s+([^>]+)>', r1.text)
        post_data = {}
        for inp in inputs:
            name_m = re.search(r'name="([^"]+)"', inp)
            val_m = re.search(r'value="([^"]*)"', inp)
            if name_m:
                name = name_m.group(1)
                val = val_m.group(1) if val_m else ""
                if "verify" in name:
                    post_data[name] = val
                else:
                    post_data[name] = url
        print("Submitting post_data:", post_data)
        r2 = await session.post("https://musicaldown.com/download", data=post_data, headers={"Referer": "https://musicaldown.com/en"}, impersonate="chrome", timeout=15)
        # Find all <a> tags
        a_tags = re.findall(r'<a\s+[^>]*href="([^"]+)"[^>]*>(.*?)</a>', r2.text, re.DOTALL)
        for href, text in a_tags:
            clean_text = re.sub(r'<[^>]+>', '', text).strip()
            if "download" in clean_text.lower() or "mp4" in clean_text.lower() or "direct" in clean_text.lower():
                print(f"BUTTON: '{clean_text}' -> {href}")

asyncio.run(print_musicaldown_buttons())
