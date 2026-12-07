"""Интеграционные тесты бизнес-логики (in-process) + stdio-smoke (subprocess).

Запуск: python -m pytest tests/ -q
"""

import asyncio
import os
import subprocess
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ["PRODUCT_MCP_DB"] = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "test_shop.db")

from adapters.messengers import MaxAdapter, WhatsAppAdapter  # noqa: E402
from mcp_server.database import init_db  # noqa: E402
from telegram_bot.assistant import ShopAssistant  # noqa: E402
from telegram_bot.local_client import LocalShopClient  # noqa: E402

if os.path.exists(os.environ["PRODUCT_MCP_DB"]):
    os.remove(os.environ["PRODUCT_MCP_DB"])
init_db()


def test_full_purchase_flow():
    """Каталог → поиск → регистрация → заказ → итог по позициям."""
    async def run():
        client = LocalShopClient()
        # 1. Каталог не пустой
        products = await client.list_products()
        assert len(products) >= 8

        # 2. Поиск по подстроке
        found = await client.search_products("креветк")
        assert len(found) == 2

        # 3. Карточка товара
        card = await client.get_product(found[0]["id"])
        assert card["price"] > 0 and card["unit"] in ("кг", "шт")

        # 4. Регистрация участника
        reg = await client.add_customer("Иван Иванов", "telegram", "42",
                                        "Москва, ул. Речная, 1", "+79990000001")
        assert "customer_id" in reg
        me = await client.get_customer("telegram", "42")
        assert me["full_name"] == "Иван Иванов"

        # 5. Заказ: 0.5 кг креветок и 1 кг мидий (id 7)
        order = await client.create_order("telegram", "42", [
            {"product_id": found[0]["id"], "quantity": 0.5},
            {"product_id": 7, "quantity": 1.0},
        ])
        assert "order_id" in order

        # 6. Стоимость по позициям и итог
        detail = await client.get_order(order["order_id"])
        assert len(detail["items"]) == 2
        expected = 0.5 * found[0]["price"] \
            + 1.0 * detail["items"][1]["price_at_order"]
        assert abs(detail["total"] - expected) < 0.01
        total = await client.get_order_total(order["order_id"])
        assert total["total"] == detail["total"]

        # 7. Список заказов участника
        orders = await client.list_orders("telegram", "42")
        assert len(orders) == 1 and orders[0]["total"] > 0

    asyncio.run(run())


def test_assistant_dialog():
    """Диалог с ассистентом: каталог, регистрация, оформление, «мои заказы»."""
    async def run():
        bot = ShopAssistant(LocalShopClient())

        answer = await bot.reply("telegram", "1001", "Пётр", "привет")
        assert "Рыба и морепродукты" in answer

        answer = await bot.reply("telegram", "1001", "Пётр", "каталог")
        assert "Креветка" in answer and "₽" in answer

        answer = await bot.reply("telegram", "1001", "Пётр", "найди икру")
        assert "Икра" in answer

        answer = await bot.reply("telegram", "1001", "Пётр",
                                 "регистрация: Пётр Петров; СПб, наб. Рыбная, 2")
        assert "зарегистрированы" in answer.lower()

        answer = await bot.reply("telegram", "1001", "Пётр",
                                 "оформить Пётр Петров; СПб, наб. Рыбная, 2; 9:0.25, 7:1")
        assert "заказ оформлен" in answer.lower()
        assert "Итого" in answer

        answer = await bot.reply("telegram", "1001", "Пётр", "мои заказы")
        assert "Заказ №" in answer

    asyncio.run(run())


def test_whatsapp_and_max_adapters():
    """Один и тот же ассистент обслуживает WhatsApp и MAX."""
    async def run():
        assistant = ShopAssistant(LocalShopClient())

        async def handler(incoming):
            return await assistant.reply(incoming.messenger,
                                         incoming.messenger_id,
                                         incoming.user_name,
                                         incoming.text)

        wa = WhatsAppAdapter()
        reply = await wa.emulate_incoming("+79991112233", "каталог", handler)
        assert "Креветка" in reply
        assert wa.sent[-1].messenger == "whatsapp"

        mx = MaxAdapter()
        reply = await mx.emulate_incoming("max-user-7", "найди треску", handler)
        assert "Треска" in reply
        assert mx.sent[-1].messenger == "max"

    asyncio.run(run())


def test_stdio_mcp_transport():
    """Реальный MCP-контракт через stdio: список инструментов и вызов tool."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    try:
        result = subprocess.run(
            [sys.executable, "-u", os.path.join("tests", "stdio_smoke.py")],
            cwd=root, capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=90,
        )
    except subprocess.TimeoutExpired as exc:
        pytest.fail(
            "stdio_smoke.py завис (90 c). Частичный вывод: "
            f"stdout={exc.output!r} stderr={exc.stderr!r}"
        )
    assert result.returncode == 0, result.stderr
    assert "PRODUCTS: 10" in result.stdout
    assert "SEARCH: 2" in result.stdout
    assert "CARD: Икра красная горбуши" in result.stdout
