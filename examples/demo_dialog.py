"""Скрипт демонстрационного диалога с ботом.

Запуск: python examples/demo_dialog.py
Использует локальный клиент (без subprocess): инициализирует базу,
проводит типовую переписку участника с ботом и печатает транскрипт.
"""

import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Демо всегда стартует с чистой базой — до импорта модулей БД
os.environ["PRODUCT_MCP_DB"] = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data", "demo_dialog.db")
if os.path.exists(os.environ["PRODUCT_MCP_DB"]):
    os.remove(os.environ["PRODUCT_MCP_DB"])

from mcp_server.database import init_db  # noqa: E402
from telegram_bot.assistant import ShopAssistant  # noqa: E402
from telegram_bot.local_client import LocalShopClient  # noqa: E402

USER_ID = "demo-user-1"
FULL_NAME = "Иван Иванов"
ADDRESS = "Москва, ул. Речная, 1"

DIALOG = [
    "/start",
    "каталог",
    "найди креветки",
    "товар 9",
    f"регистрация: {FULL_NAME}; {ADDRESS}",
    f"оформить {FULL_NAME}; {ADDRESS}; 9:0.25, 7:1",
    "мои заказы",
    "заказ 1",
]


async def build_dialog() -> list[tuple[str, str]]:
    """Возвращает переписку в виде [("user"|"bot", текст), ...]."""
    init_db()
    bot = ShopAssistant(LocalShopClient())
    turns: list[tuple[str, str]] = []
    for message in DIALOG:
        turns.append(("user", message))
        answer = await bot.reply("telegram", USER_ID, FULL_NAME, message)
        turns.append(("bot", answer))
    return turns


def render_text(turns: list[tuple[str, str]]) -> str:
    lines = ["Демонстрационная переписка с ботом «Рыба и морепродукты»",
             "=" * 60]
    for who, text in turns:
        label = "Участник" if who == "user" else "Бот"
        for i, line in enumerate(text.splitlines()):
            prefix = f"{label}: " if i == 0 else " " * (len(label) + 2)
            lines.append(prefix + line)
        lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    print(render_text(asyncio.run(build_dialog())))
