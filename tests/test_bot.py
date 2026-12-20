import os
from unittest.mock import AsyncMock

from app.bot.handlers import create_router, start
from app.bot.health import MAX_AGE_SECONDS, beat, is_healthy
from app.bot.webapp_url import WebAppUrl


async def test_start_shows_webapp_button():
    message = AsyncMock()
    message.from_user.first_name = "<Ann>"
    await start(message, WebAppUrl("https://example.com"))
    text = message.answer.await_args.args[0]
    markup = message.answer.await_args.kwargs["reply_markup"]
    assert "&lt;Ann&gt;" in text
    assert markup.inline_keyboard[0][0].web_app.url == "https://example.com"


async def test_start_without_url_has_no_webapp_button():
    message = AsyncMock()
    message.from_user.first_name = "Ann"
    await start(message, WebAppUrl())
    markup = message.answer.await_args.kwargs["reply_markup"]
    assert all(button.web_app is None for row in markup.inline_keyboard for button in row)


def test_router_has_handlers():
    router = create_router()
    assert router.message.handlers and router.callback_query.handlers and router.errors.handlers


async def test_heartbeat_only_on_successful_api_call(tmp_path):
    path = tmp_path / "beat"
    bot = AsyncMock()
    bot.get_me.side_effect = OSError
    await beat(bot, path)
    assert not is_healthy(path)

    bot.get_me.side_effect = None
    await beat(bot, path)
    assert is_healthy(path)

    old = path.stat().st_mtime - MAX_AGE_SECONDS - 1
    os.utime(path, (old, old))
    assert not is_healthy(path)
