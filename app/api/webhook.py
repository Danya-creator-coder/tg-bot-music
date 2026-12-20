import hashlib
import hmac
import logging
import os

from aiogram import Bot, Dispatcher
from aiogram.types import BotCommand, MenuButtonWebApp, Update, WebAppInfo

from app.bot.handlers import create_router
from app.bot.webapp_url import WebAppUrl

PATH = "/telegram/webhook"
SECRET_HEADER = "X-Telegram-Bot-Api-Secret-Token"  # noqa: S105

logger = logging.getLogger(__name__)


class TelegramWebhook:
    def __init__(self, bot: Bot, base_url: str) -> None:
        self._bot = bot
        self._base_url = base_url.rstrip("/")
        version = os.getenv("RENDER_GIT_COMMIT", "")[:7]
        self._webapp_url = f"{self._base_url}/?v={version}" if version else self._base_url
        self._secret = hmac.new(bot.token.encode(), b"webhook", hashlib.sha256).hexdigest()
        self._dispatcher = Dispatcher(webapp=WebAppUrl(self._webapp_url))
        self._dispatcher.include_router(create_router())

    async def start(self) -> None:
        await self._bot.set_webhook(
            self._base_url + PATH,
            secret_token=self._secret,
            allowed_updates=self._dispatcher.resolve_used_update_types(),
        )
        await self._bot.set_my_commands(
            [
                BotCommand(command="start", description="Главное меню"),
                BotCommand(command="help", description="Как пользоваться"),
            ]
        )
        await self._bot.set_chat_menu_button(
            menu_button=MenuButtonWebApp(text="🎧 Поиск", web_app=WebAppInfo(url=self._webapp_url))
        )
        logger.info("Webhook is set for %s", self._base_url)

    async def close(self) -> None:
        await self._bot.session.close()

    def is_authorized(self, secret: str) -> bool:
        return hmac.compare_digest(secret.encode(), self._secret.encode())

    async def handle(self, payload: dict) -> None:
        update = Update.model_validate(payload, context={"bot": self._bot})
        await self._dispatcher.feed_update(self._bot, update)
