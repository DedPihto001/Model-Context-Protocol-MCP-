"""stdio-smoke: реальный MCP-контракт через subprocess-транспорт.

Запускается из tests/test_integration.py::test_stdio_mcp_transport.
"""

import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from telegram_bot.mcp_client import McpShopClient


async def main() -> None:
    async with McpShopClient() as client:
        products = await client.list_products()
        print("PRODUCTS:", len(products))
        found = await client.search_products("креветк")
        print("SEARCH:", len(found))
        card = await client.get_product(9)
        print("CARD:", card["name"])


if __name__ == "__main__":
    asyncio.run(main())
