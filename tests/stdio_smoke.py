"""stdio-smoke: реальный MCP-контракт через subprocess-транспорт.

Запускается из tests/test_integration.py::test_stdio_mcp_transport.
Печатает маркеры прогресса (flush) — при зависании видно, на каком шаге.
"""

import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def log(msg: str) -> None:
    print(f"[{msg}]", flush=True)


async def main() -> None:
    log("IMPORT_CLIENT")
    from telegram_bot.mcp_client import McpShopClient

    log("ENTER_CLIENT")
    async with McpShopClient() as client:
        log("CONNECTED")
        products = await client.list_products()
        print("PRODUCTS:", len(products), flush=True)
        found = await client.search_products("креветк")
        print("SEARCH:", len(found), flush=True)
        card = await client.get_product(9)
        print("CARD:", card["name"], flush=True)
    log("CLIENT_CLOSED")


if __name__ == "__main__":
    log("START")
    asyncio.run(main())
    log("DONE")
