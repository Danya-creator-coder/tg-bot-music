import asyncio
import logging

import aiohttp
from aiogram import Bot
from aiogram.types import MenuButtonWebApp, WebAppInfo

logger = logging.getLogger(__name__)


class WebAppUrl:
    def __init__(self, static_url: str = "", tunnel_metrics_url: str = "") -> None:
        self._static = static_url.strip()
        self._metrics = tunnel_metrics_url.rstrip("/")

    async def get(self) -> str:
        if self._static:
            return self._static
        if not self._metrics:
            return ""
        try:
            timeout = aiohttp.ClientTimeout(total=3)
            async with (
                aiohttp.ClientSession(timeout=timeout) as session,
                session.get(f"{self._metrics}/quicktunnel") as response,
            ):
                hostname = (await response.json(content_type=None)).get("hostname")
        except (aiohttp.ClientError, TimeoutError, ValueError) as error:
            logger.debug("Tunnel is not ready: %s", type(error).__name__)
            return ""
        return f"https://{hostname}" if hostname else ""


async def sync_menu_button(bot: Bot, webapp: WebAppUrl, interval: int = 30) -> None:
    current = ""
    while True:
        url = await webapp.get()
        if url and url != current:
            try:
                await bot.set_chat_menu_button(
                    menu_button=MenuButtonWebApp(text="🎧 Поиск", web_app=WebAppInfo(url=url))
                )
            except Exception as error:
                logger.warning("Menu button update failed: %s", type(error).__name__)
            else:
                current = url
                logger.info("Web app is available at %s", url)
        await asyncio.sleep(interval if current else 3)
