import asyncio
from curl_cffi.requests import AsyncSession

BAKONG_API_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJkYXRhIjp7ImlkIjoiMTE3YTYxZGFiZGI4NDI2ZCJ9LCJpYXQiOjE3ODQ4MjQwNjIsImV4cCI6MTc5MjYwMDA2Mn0._0fe-7upa9j-HM5BcxR29qd5eZwjPLVVA1hq34trJ_k"

async def test_bakong_md5():
    md5_hash = "a4ee2f67d721707921bfe51439650c60"
    url = "https://api-bakong.nbc.gov.kh/v1/check_transaction_by_md5"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {BAKONG_API_TOKEN}"
    }
    payload = {"md5": md5_hash}
    async with AsyncSession() as session:
        resp = await session.post(url, json=payload, headers=headers, timeout=10)
        print("Status code:", resp.status_code)
        with open("scratch/bakong_api_resp.json", "w", encoding="utf-8") as f:
            f.write(resp.text)
        print("Done")

asyncio.run(test_bakong_md5())
