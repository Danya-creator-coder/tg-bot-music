import logging
from html import escape

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    CallbackQuery,
    ErrorEvent,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
    WebAppInfo,
)

from app.bot.webapp_url import WebAppUrl

logger = logging.getLogger(__name__)

HELP_TEXT = (
    "<b>Как пользоваться</b>\n\n"
    "1️⃣ Нажми «Открыть поиск»\n"
    "2️⃣ Начни вводить название песни или артиста\n"
    "3️⃣ Выбери из 5 вариантов и нажми, чтобы послушать\n\n"
    "<i>Небольшие опечатки не страшны.</i>"
)
NOT_READY_TEXT = "\n\n⏳ Интерфейс ещё запускается, отправь /start через несколько секунд."


def start_text(name: str) -> str:
    return (
        f"🎵 <b>Привет, {escape(name)}!</b>\n\n"
        "Я <b>Nova Music</b>: найду песню, даже если в названии опечатка.\n\n"
        "🔎 Живой поиск по мере набора\n"
        "▶️ Плеер прямо в Telegram\n"
        "💿 Обложки и ссылки на полный трек\n\n"
        "Жми кнопку ниже 👇"
    )


def keyboard(url: str, *, with_help: bool = True) -> InlineKeyboardMarkup | None:
    rows = []
    if url:
        rows.append([InlineKeyboardButton(text="🎧 Открыть поиск", web_app=WebAppInfo(url=url))])
    if with_help:
        rows.append([InlineKeyboardButton(text="❓ Как пользоваться", callback_data="help")])
    return InlineKeyboardMarkup(inline_keyboard=rows) if rows else None


async def start(message: Message, webapp: WebAppUrl) -> None:
    url = await webapp.get()
    text = start_text(message.from_user.first_name if message.from_user else "друг")
    await message.answer(
        text if url else text + NOT_READY_TEXT, parse_mode="HTML", reply_markup=keyboard(url)
    )


async def help_command(message: Message, webapp: WebAppUrl) -> None:
    url = await webapp.get()
    await message.answer(HELP_TEXT, parse_mode="HTML", reply_markup=keyboard(url, with_help=False))


async def help_button(callback: CallbackQuery, webapp: WebAppUrl) -> None:
    await callback.answer()
    if callback.message:
        url = await webapp.get()
        await callback.message.answer(
            HELP_TEXT, parse_mode="HTML", reply_markup=keyboard(url, with_help=False)
        )


async def on_error(event: ErrorEvent) -> None:
    logger.error("Update %s failed", event.update.update_id, exc_info=event.exception)


def create_router() -> Router:
    router = Router(name="common")
    router.message.register(start, CommandStart())
    router.message.register(help_command, Command("help"))
    router.message.register(help_command, F.text, F.chat.type == "private")
    router.callback_query.register(help_button, F.data == "help")
    router.errors.register(on_error)
    return router
