import asyncio

from aiogram import Bot

from app.config import Settings


async def main() -> None:
    async with Bot(Settings().bot_token.get_secret_value()) as bot:
        await bot.delete_webhook()
    print("Webhook удалён")


if __name__ == "__main__":
    asyncio.run(main())
