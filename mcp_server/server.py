"""MCP-сервер product-mcp: инструменты для продукции, участников и заказов.

Запуск: python -m mcp_server.server
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:  # mcp 1.x
    from mcp.server.fastmcp import FastMCP as _Server
except ImportError:  # mcp 2.x: FastMCP переименован в MCPServer
    from mcp.server.mcpserver import MCPServer as _Server

from mcp_server.database import get_connection, init_db

mcp = _Server("product-mcp")


# ---------- Продукция ----------

@mcp.tool()
def list_products(category: str | None = None) -> str:
    """Вернуть перечень продукции. Можно отфильтровать по категории
    (рыба, морепродукты, икра)."""
    query = "SELECT * FROM products"
    params: tuple = ()
    if category:
        query += " WHERE category = ?"
        params = (category,)
    query += " ORDER BY category, name"
    with get_connection() as conn:
        rows = conn.execute(query, params).fetchall()
    return json.dumps([dict(r) for r in rows], ensure_ascii=False)


@mcp.tool()
def search_products(query: str) -> str:
    """Найти продукцию по названию или описанию (подстрока/основа слова,
    без учёта регистра и русских словоформ: «икру» найдёт «икра»)."""
    words = [w.strip(".,!?") for w in query.casefold().split()]

    def matches(text_cf: str) -> bool:
        text_words = text_cf.split()
        for w in words:
            if len(w) < 3:
                if w in text_cf:
                    return True
                continue
            if w in text_cf:
                return True
            for tw in text_words:
                # общий префикс-основа от 3 символов: «икру»~«икра», «треску»~«треска»
                n = 0
                for a, b in zip(tw, w):
                    if a != b:
                        break
                    n += 1
                if n >= 3:
                    return True
        return False

    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM products ORDER BY name").fetchall()
    matched = [r for r in rows
               if matches(r["name"].casefold())
               or matches(r["description"].casefold())]
    return json.dumps([dict(r) for r in matched], ensure_ascii=False)


@mcp.tool()
def get_product(product_id: int) -> str:
    """Получить карточку продукта по id: характеристики и цену."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM products WHERE id = ?", (product_id,)
        ).fetchone()
    if row is None:
        return json.dumps({"error": "product not found"}, ensure_ascii=False)
    return json.dumps(dict(row), ensure_ascii=False)


# ---------- Участники ----------

@mcp.tool()
def add_customer(full_name: str, messenger: str, messenger_id: str,
                 delivery_address: str, phone: str = "") -> str:
    """Зарегистрировать участника группы: ФИО, мессенджер (telegram/whatsapp/max),
    id в мессенджере, адрес доставки, телефон."""
    with get_connection() as conn:
        try:
            cur = conn.execute(
                "INSERT INTO customers (full_name, messenger, messenger_id, phone,"
                " delivery_address) VALUES (?, ?, ?, ?, ?)",
                (full_name, messenger, messenger_id, phone, delivery_address),
            )
            conn.commit()
            customer_id = cur.lastrowid
        except Exception as exc:  # UNIQUE(messenger, messenger_id)
            return json.dumps({"error": str(exc)}, ensure_ascii=False)
    return json.dumps({"customer_id": customer_id}, ensure_ascii=False)


@mcp.tool()
def get_customer(messenger: str, messenger_id: str) -> str:
    """Найти участника по мессенджеру и его id (ФИО, телефон, адрес доставки)."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM customers WHERE messenger = ? AND messenger_id = ?",
            (messenger, messenger_id),
        ).fetchone()
    if row is None:
        return json.dumps({"error": "customer not found"}, ensure_ascii=False)
    return json.dumps(dict(row), ensure_ascii=False)


# ---------- Заказы ----------

@mcp.tool()
def create_order(messenger: str, messenger_id: str,
                 items: list[dict]) -> str:
    """Оформить заказ участника. items — список вида
    [{"product_id": 1, "quantity": 0.5}, ...]. Возвращает номер заказа."""
    with get_connection() as conn:
        customer = conn.execute(
            "SELECT id FROM customers WHERE messenger = ? AND messenger_id = ?",
            (messenger, messenger_id),
        ).fetchone()
        if customer is None:
            return json.dumps(
                {"error": "customer not found — сначала зарегистрируйте участника"},
                ensure_ascii=False,
            )
        cur = conn.execute(
            "INSERT INTO orders (customer_id) VALUES (?)", (customer["id"],)
        )
        order_id = cur.lastrowid
        for item in items:
            product = conn.execute(
                "SELECT id, price FROM products WHERE id = ?",
                (item["product_id"],),
            ).fetchone()
            if product is None:
                conn.rollback()
                return json.dumps(
                    {"error": f"product {item['product_id']} not found"},
                    ensure_ascii=False,
                )
            conn.execute(
                "INSERT INTO order_items (order_id, product_id, quantity,"
                " price_at_order) VALUES (?, ?, ?, ?)",
                (order_id, product["id"], item["quantity"], product["price"]),
            )
        conn.commit()
    return json.dumps({"order_id": order_id}, ensure_ascii=False)


@mcp.tool()
def get_order(order_id: int) -> str:
    """Получить заказ с позициями: товары, количество, цены, стоимость."""
    with get_connection() as conn:
        order = conn.execute(
            "SELECT o.*, c.full_name, c.delivery_address FROM orders o"
            " JOIN customers c ON c.id = o.customer_id WHERE o.id = ?",
            (order_id,),
        ).fetchone()
        if order is None:
            return json.dumps({"error": "order not found"}, ensure_ascii=False)
        items = conn.execute(
            "SELECT oi.product_id, p.name, oi.quantity, oi.price_at_order,"
            " ROUND(oi.quantity * oi.price_at_order, 2) AS line_total"
            " FROM order_items oi JOIN products p ON p.id = oi.product_id"
            " WHERE oi.order_id = ?",
            (order_id,),
        ).fetchall()
    data = dict(order)
    data["items"] = [dict(i) for i in items]
    data["total"] = round(sum(i["line_total"] for i in data["items"]), 2)
    return json.dumps(data, ensure_ascii=False)


@mcp.tool()
def get_order_total(order_id: int) -> str:
    """Итоговая стоимость заказа по его номеру."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT ROUND(SUM(quantity * price_at_order), 2) AS total"
            " FROM order_items WHERE order_id = ?",
            (order_id,),
        ).fetchone()
    return json.dumps({"order_id": order_id, "total": row["total"] or 0.0},
                      ensure_ascii=False)


@mcp.tool()
def list_orders(messenger: str, messenger_id: str) -> str:
    """Список заказов участника с итоговой стоимостью каждого."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT o.id, o.status, o.created_at,"
            " ROUND(COALESCE(SUM(oi.quantity * oi.price_at_order), 0), 2) AS total"
            " FROM orders o"
            " JOIN customers c ON c.id = o.customer_id"
            " LEFT JOIN order_items oi ON oi.order_id = o.id"
            " WHERE c.messenger = ? AND c.messenger_id = ?"
            " GROUP BY o.id ORDER BY o.id",
            (messenger, messenger_id),
        ).fetchall()
    return json.dumps([dict(r) for r in rows], ensure_ascii=False)


if __name__ == "__main__":
    init_db()
    mcp.run()  # stdio-транспорт по умолчанию
