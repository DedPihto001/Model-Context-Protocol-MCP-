"""Telegram-бот магазина «Рыба и морепродукты».

Запуск: python -m telegram_bot.bot
Токен задаётся переменной окружения TELEGRAM_BOT_TOKEN.
"""

from __future__ import annotations

import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message

from adapters.messengers import IncomingMessage, TelegramAdapter
from telegram_bot.assistant import ShopAssistant
from telegram_bot.mcp_client import McpShopClient
from telegram_bot.system_prompt import SYSTEM_PROMPT  # noqa: F401  (см. LLM-обёртку ниже)


def build_dispatcher(client: McpShopClient) -> Dispatcher:
    dp = Dispatcher()
    assistant = ShopAssistant(client)

    @dp.message(Command("start"))
    async def cmd_start(message: Message) -> None:
        await message.answer(await assistant.reply(
            "telegram", str(message.from_user.id),
            message.from_user.full_name, "/start"))

    @dp.message(F.text)
    async def on_text(message: Message) -> None:
        await message.answer(await assistant.reply(
            "telegram", str(message.from_user.id),
            message.from_user.full_name, message.text))

    return dp


async def main() -> None:
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token:
        raise SystemExit("Задайте TELEGRAM_BOT_TOKEN в переменных окружения")

    bot = Bot(token=token)
    adapter = TelegramAdapter(bot)
    # Клиент MCP живёт в течение всей работы бота
    async with McpShopClient() as client:
        dp = build_dispatcher(client)
        await adapter._bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(adapter._bot)


if __name__ == "__main__":
    asyncio.run(main())
