"""Локальный клиент магазина: тот же интерфейс, что у McpShopClient,
но вызывает инструменты MCP-сервера в процессе (без subprocess).

Используется в тестах и для демо без stdio-транспорта.
"""

from __future__ import annotations

import json

from mcp_server import server


class LocalShopClient:
    """Реализует тот же контракт, что McpShopClient, но синхронно."""

    async def list_products(self, category: str | None = None):
        return json.loads(server.list_products(category))

    async def search_products(self, query: str):
        return json.loads(server.search_products(query))

    async def get_product(self, product_id: int):
        return json.loads(server.get_product(product_id))

    async def add_customer(self, full_name: str, messenger: str,
                           messenger_id: str, delivery_address: str,
                           phone: str = ""):
        return json.loads(server.add_customer(
            full_name, messenger, messenger_id, delivery_address, phone))

    async def get_customer(self, messenger: str, messenger_id: str):
        return json.loads(server.get_customer(messenger, messenger_id))

    async def create_order(self, messenger: str, messenger_id: str, items: list):
        return json.loads(server.create_order(messenger, messenger_id, items))

    async def get_order(self, order_id: int):
        return json.loads(server.get_order(order_id))

    async def get_order_total(self, order_id: int):
        return json.loads(server.get_order_total(order_id))

    async def list_orders(self, messenger: str, messenger_id: str):
        return json.loads(server.list_orders(messenger, messenger_id))
