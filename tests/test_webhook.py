from unittest.mock import AsyncMock

import pytest
from aiogram import Bot
from fastapi.testclient import TestClient

from app.api.main import app
from app.api.webhook import PATH, SECRET_HEADER, TelegramWebhook

UPDATE = {
    "update_id": 1,
    "message": {
        "message_id": 1,
        "date": 0,
        "chat": {"id": 5, "type": "private"},
        "from": {"id": 5, "is_bot": False, "first_name": "Ann"},
        "text": "/start",
    },
}


@pytest.fixture
def webhook():
    service = TelegramWebhook(Bot("123456:test"), "https://example.com/")
    service.handle = AsyncMock()
    app.state.webhook = service
    yield service
    app.state.webhook = None


def post(secret):
    return TestClient(app).post(PATH, json=UPDATE, headers={SECRET_HEADER: secret})


def test_update_with_valid_secret_is_handled(webhook):
    assert post(webhook._secret).status_code == 200
    webhook.handle.assert_awaited_once_with(UPDATE)


@pytest.mark.parametrize("secret", ["", "wrong"])
def test_wrong_secret_is_rejected(webhook, secret):
    assert post(secret).status_code == 401
    webhook.handle.assert_not_awaited()


def test_webhook_is_off_without_public_url():
    app.state.webhook = None
    assert post("x").status_code == 404


async def test_start_registers_url_and_secret():
    bot = AsyncMock()
    bot.token = "123456:test"
    service = TelegramWebhook(bot, "https://example.com/")
    await service.start()
    assert bot.set_webhook.await_args.args == ("https://example.com" + PATH,)
    assert bot.set_webhook.await_args.kwargs["secret_token"] == service._secret
    assert "message" in bot.set_webhook.await_args.kwargs["allowed_updates"]


async def test_update_reaches_start_handler():
    bot = AsyncMock()
    bot.token = "123456:test"
    bot.id = 123456
    await TelegramWebhook(bot, "https://example.com").handle(UPDATE)
    method = bot.await_args.args[0]
    assert "Ann" in method.text
