import asyncio
import contextlib
import sys

from aiogram import Bot, Dispatcher
from aiogram.types import BotCommand
from aiogram.utils.token import TokenValidationError
from pydantic import ValidationError

from app.bot.handlers import create_router
from app.bot.health import heartbeat_loop
from app.bot.webapp_url import WebAppUrl, sync_menu_button
from app.config import Settings
from app.logging import setup_logging


async def run(bot: Bot, webapp: WebAppUrl) -> None:
    dp = Dispatcher(webapp=webapp)
    dp.include_router(create_router())

    async with bot:
        tasks = [
            asyncio.create_task(heartbeat_loop(bot)),
            asyncio.create_task(sync_menu_button(bot, webapp)),
        ]
        try:
            await bot.set_my_commands(
                [
                    BotCommand(command="start", description="Главное меню"),
                    BotCommand(command="help", description="Как пользоваться"),
                ]
            )
            await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
        finally:
            for task in tasks:
                task.cancel()
            for task in tasks:
                with contextlib.suppress(asyncio.CancelledError):
                    await task


def main() -> None:
    try:
        settings = Settings()
        bot = Bot(settings.bot_token.get_secret_value())
    except ValidationError as error:
        sys.exit(f"Ошибка настроек: {error}")
    except TokenValidationError:
        sys.exit("BOT_TOKEN неверного формата: скопируй токен из @BotFather целиком")

    setup_logging(settings.log_level)
    asyncio.run(run(bot, WebAppUrl(settings.webapp_url, settings.tunnel_metrics_url)))


if __name__ == "__main__":
    main()
