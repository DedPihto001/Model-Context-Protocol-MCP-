"""Ассистент продавца: превращает сообщение участника в ответ,
опираясь на данные инструментов MCP (McpShopClient).

Детерминированная логика (без внешнего LLM) — учебная реализация;
системный промт (system_prompt.SYSTEM_PROMPT) передаётся LLM-обёртке
при наличии ключа OPENAI_API_KEY, иначе используется этот rule-based мозг.
"""

from __future__ import annotations

from telegram_bot.mcp_client import McpShopClient

CATALOG_WORDS = ("каталог", "что есть", "ассортимент", "прайс", "витрина")
CATEGORY_WORDS = {"рыба": "рыба", "морепродукты": "морепродукты", "икра": "икра"}


class ShopAssistant:
    def __init__(self, client: McpShopClient) -> None:
        self._client = client

    async def reply(self, messenger: str, messenger_id: str,
                    user_name: str, text: str) -> str:
        t = text.strip().lower()

        if t in ("/start", "привет", "здравствуйте", "добрый день", "hi", "hello"):
            return ("Здравствуйте! Я бот закупочной группы «Рыба и морепродукты».\n"
                    "Команды: «каталог», «найди <название>», «оформить ...», "
                    "«мои заказы», «заказ <номер>», «регистрация: ФИО; адрес».")

        if t.startswith("регистрация"):
            return await self._register(messenger, messenger_id, text)

        if any(w in t for w in CATALOG_WORDS) or t in CATEGORY_WORDS:
            category = CATEGORY_WORDS.get(t)
            products = await self._client.list_products(category)
            return self._format_products(products)

        if t.startswith("найди") or t.startswith("поиск"):
            query = text.split(maxsplit=1)[1] if len(text.split(maxsplit=1)) > 1 else ""
            products = await self._client.search_products(query)
            return self._format_products(products)

        if t.startswith("товар") or t.startswith("карточка"):
            try:
                pid = int(text.split()[1])
            except (IndexError, ValueError):
                return "Укажите id товара: «товар 3»"
            product = await self._client.get_product(pid)
            return self._format_product_card(product)

        if t.startswith("мои заказы"):
            orders = await self._client.list_orders(messenger, messenger_id)
            if "error" in orders or not orders:
                return ("У вас пока нет заказов. Чтобы оформить, напишите:\n"
                        "«оформить ФИО; адрес доставки; id:количество, id:количество»")
            lines = [f"Заказ №{o['id']} — {o['status']} — {o['total']:.2f} ₽"
                     for o in orders]
            return "Ваши заказы:\n" + "\n".join(lines)

        if t.startswith("заказ") or t.startswith("итог"):
            try:
                oid = int(text.split()[1])
            except (IndexError, ValueError):
                return "Укажите номер заказа: «заказ 1»"
            order = await self._client.get_order(oid)
            return self._format_order(order)

        if t.startswith("оформить"):
            return await self._create_order(messenger, messenger_id, text)

        return ("Не понял запрос. Попробуйте: «каталог», «найди креветки», "
                "«оформить Иван Иванов; Москва, ул. Речная 1; 1:0.5, 6:2».")

    # ---------- команды ----------

    async def _register(self, messenger: str, messenger_id: str, text: str) -> str:
        # формат: регистрация: ФИО; адрес
        try:
            body = text.split(":", 1)[1]
            full_name, address = [p.strip() for p in body.split(";")]
        except (IndexError, ValueError):
            return "Формат: «регистрация: Иван Иванов; Москва, ул. Речная, 1»"
        result = await self._client.add_customer(full_name, messenger,
                                                 messenger_id, address)
        if "error" in result:
            return "Вы уже зарегистрированы — можно оформлять заказ."
        return (f"Готово, {full_name}! Вы зарегистрированы.\n"
                f"Адрес доставки: {address}")

    async def _create_order(self, messenger: str, messenger_id: str,
                            text: str) -> str:
        # формат: оформить ФИО; адрес; id:количество, id:количество
        try:
            body = text[len("оформить"):].strip()
            full_name, address, items_raw = [p.strip() for p in body.split(";")]
            items = []
            for pair in items_raw.split(","):
                pid, qty = pair.split(":")
                items.append({"product_id": int(pid), "quantity": float(qty)})
        except (IndexError, ValueError):
            return ("Формат: «оформить Иван Иванов; Москва, ул. Речная, 1; 1:0.5, 6:2»\n"
                    "(id и количество позиций через запятую)")

        customer = await self._client.get_customer(messenger, messenger_id)
        if "error" in customer:
            reg = await self._client.add_customer(full_name, messenger,
                                                  messenger_id, address)
            if "error" in reg:
                return "Ошибка регистрации: вы уже зарегистрированы с другими данными."

        order = await self._client.create_order(messenger, messenger_id, items)
        if "error" in order:
            return f"Не удалось оформить заказ: {order['error']}"
        return await self._format_new_order(order["order_id"], full_name)

    async def _format_new_order(self, order_id: int, full_name: str) -> str:
        order = await self._client.get_order(order_id)
        items_text = self._format_order(order)
        return f"{full_name}, ваш заказ оформлен!\n{items_text}"

    # ---------- форматирование ----------

    @staticmethod
    def _format_products(products: list) -> str:
        if not products:
            return "Ничего не найдено."
        lines = []
        for p in products:
            lines.append(
                f"{p['id']}. {p['name']} — {p['price']:.2f} ₽/{p['unit']} "
                f"(остаток: {p['stock']:g} {p['unit']})"
            )
        return "Каталог:\n" + "\n".join(lines)

    @staticmethod
    def _format_product_card(p: dict) -> str:
        if "error" in p:
            return "Товар не найден."
        return (f"{p['name']}\n"
                f"Категория: {p['category']}\n"
                f"{p['description']}\n"
                f"Фасовка: {p['package']}, страна: {p['origin']}, "
                f"срок годности: {p['shelf_life_days']} дн.\n"
                f"Цена: {p['price']:.2f} ₽/{p['unit']}, "
                f"остаток: {p['stock']:g} {p['unit']}")

    @staticmethod
    def _format_order(order: dict) -> str:
        if "error" in order:
            return "Заказ не найден."
        lines = [
            f"{i['name']} — {i['quantity']:g} × {i['price_at_order']:.2f} ₽"
            f" = {i['line_total']:.2f} ₽"
            for i in order["items"]
        ]
        return (f"Заказ №{order['id']} ({order['status']}):\n"
                + "\n".join(lines)
                + f"\nИтого: {order['total']:.2f} ₽")
