# product-mcp

Чат-бот закупочной группы «Рыба и морепродукты» на базе **Model Context Protocol**:
MCP-сервер с SQLite-базой (продукция, участники, заказы) + боты-мессенджеры,
подключённые к серверу через MCP-клиент (stdio).

## Структура

```
product-mcp/
├── mcp_server/          # MCP-сервер (FastMCP)
│   ├── server.py        #   инструменты: продукция, участники, заказы
│   └── database.py      #   SQLite: схема + сид-данные (10 позиций)
├── telegram_bot/
│   ├── bot.py           #   aiogram-бот, запуск через TELEGRAM_BOT_TOKEN
│   ├── mcp_client.py    #   клиент MCP (stdio-транспорт)
│   ├── assistant.py     #   логика ответов на основе инструментов MCP
│   └── system_prompt.py #   системный промт продавца
├── adapters/
│   └── messengers.py    #   BaseMessengerAdapter + Telegram/WhatsApp/MAX
├── tests/
│   └── test_integration.py  # каталог → регистрация → заказ → итог; адаптеры
├── PROMPT.md            # промт на основе задания урока
├── requirements.txt
└── README.md
```

## Возможности

- Каталог продукции с характеристиками (фасовка, страна, срок годности) и ценами.
- Регистрация участников группы: ФИО, мессенджер, адрес доставки.
- Оформление заказов; ответы по позициям и итоговой стоимости.
- Три канала: Telegram (реальный, aiogram), WhatsApp и MAX (адаптеры-эмуляторы
  с общим интерфейсом `BaseMessengerAdapter` — точка подключения реальных API
  помечена в коде).

## Инструменты MCP

| Инструмент | Назначение |
|---|---|
| `list_products` | перечень продукции (опц. по категории) |
| `search_products` | поиск по названию/описанию |
| `get_product` | карточка товара по id |
| `add_customer` | регистрация участника |
| `get_customer` | данные участника |
| `create_order` | оформление заказа |
| `get_order` | заказ с позициями и суммой |
| `get_order_total` | итоговая стоимость заказа |
| `list_orders` | заказы участника |

## Запуск

```bash
pip install -r requirements.txt
python -m pytest tests/ -q                 # тесты
python -m mcp_server.server                # MCP-сервер (stdio)
set TELEGRAM_BOT_TOKEN=<токен>             # Windows: set, PowerShell: $env:
python -m telegram_bot.bot                 # Telegram-бот
```

Примеры сообщений боту: `каталог`, `найди креветки`,
`регистрация: Иван Иванов; Москва, ул. Речная, 1`,
`оформить Иван Иванов; Москва, ул. Речная, 1; 1:0.5, 6:2`, `мои заказы`, `заказ 1`.
