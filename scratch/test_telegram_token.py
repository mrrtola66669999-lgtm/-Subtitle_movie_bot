import asyncio
from telegram import Bot

async def main():
    token = "8826256703:AAFBowNzm3-w89tIaDsPPiouSevuc_vNCW8"
    bot = Bot(token=token)
    try:
        me = await bot.get_me()
        print("Bot is valid! Username:", me.username)
    except Exception as e:
        print("Error validating token:", e)

asyncio.run(main())
