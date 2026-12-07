"""Клиент для MCP-сервера product-mcp (stdio-транспорт).

Используется ботом любого мессенджера и тестами.
"""

from __future__ import annotations

import json
import os
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


class McpShopClient:
    """Асинхронный клиент к MCP-серверу магазина."""

    def __init__(self) -> None:
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self._params = StdioServerParameters(
            command=sys.executable,  # чтобы работало и там, где нет "python" в PATH (CI)
            args=["-m", "mcp_server.server"],
            cwd=root,
        )
        self._session: ClientSession | None = None
        self._ctx = None

    async def __aenter__(self) -> "McpShopClient":
        self._ctx = stdio_client(self._params)
        read, write = await self._ctx.__aenter__()
        self._session = ClientSession(read, write)
        await self._session.__aenter__()
        await self._session.initialize()
        return self

    async def __aexit__(self, *exc) -> None:
        if self._session is not None:
            await self._session.__aexit__(*exc)
        if self._ctx is not None:
            await self._ctx.__aexit__(*exc)

    async def _call(self, tool: str, **kwargs):
        result = await self._session.call_tool(tool, kwargs)
        return json.loads(result.content[0].text)

    # Продукция
    async def list_products(self, category: str | None = None):
        return await self._call("list_products", category=category)

    async def search_products(self, query: str):
        return await self._call("search_products", query=query)

    async def get_product(self, product_id: int):
        return await self._call("get_product", product_id=product_id)

    # Участники
    async def add_customer(self, full_name: str, messenger: str,
                           messenger_id: str, delivery_address: str,
                           phone: str = ""):
        return await self._call("add_customer", full_name=full_name,
                                messenger=messenger, messenger_id=messenger_id,
                                delivery_address=delivery_address, phone=phone)

    async def get_customer(self, messenger: str, messenger_id: str):
        return await self._call("get_customer", messenger=messenger,
                                messenger_id=messenger_id)

    # Заказы
    async def create_order(self, messenger: str, messenger_id: str, items: list):
        return await self._call("create_order", messenger=messenger,
                                messenger_id=messenger_id, items=items)

    async def get_order(self, order_id: int):
        return await self._call("get_order", order_id=order_id)

    async def get_order_total(self, order_id: int):
        return await self._call("get_order_total", order_id=order_id)

    async def list_orders(self, messenger: str, messenger_id: str):
        return await self._call("list_orders", messenger=messenger,
                                messenger_id=messenger_id)
