import asyncio
from curl_cffi.requests import AsyncSession
import json

async def inspect_gen_qr():
    token = "1043240083:pyajGJSubDI1do5byD7T5477H1o8fB0OKWU"
    gen_url = f"https://www.payment-system.dev/api/v1/?type=generate_qr&api_token={token}&amount=1.00"
    async with AsyncSession() as session:
        resp = await session.get(gen_url, impersonate="chrome", timeout=10)
        with open("scratch/gen_qr_details.json", "w", encoding="utf-8") as f:
            f.write(resp.text)
        print("Done")

asyncio.run(inspect_gen_qr())
