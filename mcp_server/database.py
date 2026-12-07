"""База данных проекта product-mcp: продукция, участники, заказы."""

import os
import sqlite3
from contextlib import closing

DB_PATH = os.environ.get(
    "PRODUCT_MCP_DB",
    os.path.join(os.path.dirname(__file__), "..", "data", "shop.db"),
)
DB_PATH = os.path.abspath(DB_PATH)

SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    description TEXT DEFAULT '',
    package TEXT DEFAULT '',          -- характеристика: вес/упаковка
    origin TEXT DEFAULT '',           -- страна происхождения
    shelf_life_days INTEGER DEFAULT 0,
    price REAL NOT NULL,              -- цена за кг или за шт
    unit TEXT NOT NULL DEFAULT 'кг',  -- кг | шт
    stock REAL NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS customers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    messenger TEXT NOT NULL DEFAULT 'telegram',
    messenger_id TEXT NOT NULL,
    phone TEXT DEFAULT '',
    delivery_address TEXT NOT NULL,
    UNIQUE(messenger, messenger_id)
);

CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    status TEXT NOT NULL DEFAULT 'new',
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS order_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL REFERENCES orders(id),
    product_id INTEGER NOT NULL REFERENCES products(id),
    quantity REAL NOT NULL,
    price_at_order REAL NOT NULL
);
"""

SEED_PRODUCTS = [
    ("Лосось сёмги с/с", "рыба", "Слабосолёный филе лосося, нарезка ломтиками",
     "200 г", "Норвегия", 30, 1450.0, "кг", 25.0),
    ("Форель радужная свежая", "рыба", "Охлаждённая потрошёная форель",
     "1 кг", "Россия", 7, 890.0, "кг", 40.0),
    ("Треска филе", "рыба", "Филе трески без кожи, заморозка",
     "800 г", "Исландия", 180, 720.0, "кг", 60.0),
    ("Скумбрия с/с", "рыба", "Слабосолёная скумбрия, спинка",
     "300 г", "Норвегия", 21, 680.0, "кг", 35.0),
    ("Креветка ваннамей", "морепродукты", "Варено-мороженая ваннамей, 31/40",
     "1 кг", "Вьетнам", 365, 1150.0, "кг", 50.0),
    ("Креветка северная", "морепродукты", "Варено-мороженая, 90/120",
     "500 г", "Россия", 180, 980.0, "кг", 30.0),
    ("Мидии в раковинах", "морепродукты", "Мороженые мидии, Чилийские",
     "1 кг", "Чили", 180, 560.0, "кг", 80.0),
    ("Кальмар тушка", "морепродукты", "Очищенная тушка кальмара, заморозка",
     "1 кг", "Россия", 180, 640.0, "кг", 45.0),
    ("Икра красная горбуши", "икра", "Зернистая икра горбуши, первый сорт",
     "250 г", "Россия", 180, 4200.0, "кг", 10.0),
    ("Краб камчатский", "морепродукты", "Конечности камчатского краба, варёные",
     "800 г", "Россия", 365, 3900.0, "кг", 8.0),
]


def get_connection(db_path: str | None = None) -> sqlite3.Connection:
    path = db_path or DB_PATH
    os.makedirs(os.path.dirname(path), exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path: str | None = None, seed: bool = True) -> None:
    with closing(get_connection(db_path)) as conn:
        conn.executescript(SCHEMA)
        if seed:
            cur = conn.execute("SELECT COUNT(*) AS c FROM products")
            if cur.fetchone()["c"] == 0:
                conn.executemany(
                    "INSERT INTO products (name, category, description, package,"
                    " origin, shelf_life_days, price, unit, stock)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    SEED_PRODUCTS,
                )
        conn.commit()
