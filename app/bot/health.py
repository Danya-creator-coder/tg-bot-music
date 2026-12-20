import asyncio
import logging
import sys
import tempfile
import time
from pathlib import Path

from aiogram import Bot

HEARTBEAT_FILE = Path(tempfile.gettempdir()) / "bot-heartbeat"
INTERVAL_SECONDS = 30
MAX_AGE_SECONDS = 90

logger = logging.getLogger(__name__)


async def beat(bot: Bot, path: Path = HEARTBEAT_FILE) -> None:
    try:
        await bot.get_me(request_timeout=10)
    except Exception as error:
        logger.warning("Heartbeat failed: %s", type(error).__name__)
    else:
        path.touch()  # noqa: ASYNC240


async def heartbeat_loop(bot: Bot) -> None:
    while True:
        await beat(bot)
        await asyncio.sleep(INTERVAL_SECONDS)


def is_healthy(path: Path = HEARTBEAT_FILE) -> bool:
    try:
        return time.time() - path.stat().st_mtime < MAX_AGE_SECONDS
    except FileNotFoundError:
        return False


if __name__ == "__main__":
    sys.exit(0 if is_healthy() else 1)
