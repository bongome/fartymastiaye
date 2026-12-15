#!/usr/bin/env python3
"""Простая консольная система заказов ресторана на SQLite."""
from __future__ import annotations

import sqlite3
from datetime import date, datetime
from pathlib import Path

DB_PATH = Path(__file__).with_name("mcdonalds.db")


def connect() -> sqlite3.Connection:
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def initialize(db: sqlite3.Connection) -> None:
    db.executescript("""
        CREATE TABLE IF NOT EXISTS menu (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL COLLATE NOCASE UNIQUE CHECK(length(trim(name)) > 0),
            category TEXT NOT NULL CHECK(length(trim(category)) > 0),
            price REAL NOT NULL CHECK(price >= 0)
        );
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT NOT NULL CHECK(length(trim(customer_name)) > 0),
            order_date TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
            menu_id INTEGER NOT NULL REFERENCES menu(id) ON DELETE RESTRICT,
            quantity INTEGER NOT NULL CHECK(quantity > 0),
            UNIQUE(order_id, menu_id)
        );
    """)
    db.commit()


def ask_text(prompt: str) -> str:
    while True:
        value = input(prompt).strip()
        if value:
            return value
        print("Поле не может быть пустым.")


def ask_int(prompt: str, minimum: int = 1) -> int:
    while True:
        try:
            value = int(input(prompt).strip())
            if value >= minimum:
                return value
        except ValueError:
            pass
        print(f"Введите целое число не меньше {minimum}.")


def ask_price() -> float:
    while True:
        try:
            value = float(input("Цена: ").strip().replace(",", "."))
            if value >= 0:
                return round(value, 2)
        except ValueError:
            pass
        print("Введите корректную цену (неотрицательное число).")


def show_menu(db: sqlite3.Connection) -> None:
    rows = db.execute("SELECT id, name, category, price FROM menu ORDER BY id").fetchall()
    if not rows:
        print("Меню пока пусто.")
        return
    print("\nID  Блюдо                         Категория          Цена")
    print("-" * 65)
    for r in rows:
        print(f"{r['id']:<3} {r['name']:<29} {r['category']:<18} {r['price']:>8.2f}")


def add_dish(db: sqlite3.Connection) -> None:
    name = ask_text("Название блюда: ")
    category = ask_text("Категория: ")
    price = ask_price()
    try:
        db.execute("INSERT INTO menu(name, category, price) VALUES (?, ?, ?)", (name, category, price))
        db.commit()
        print("Блюдо добавлено.")
    except sqlite3.IntegrityError as exc:
        print(f"Не удалось добавить блюдо: {exc}")


def add_order(db: sqlite3.Connection) -> None:
    customer = ask_text("Имя клиента: ")
    raw_date = input(f"Дата заказа [Enter — {date.today().isoformat()}]: ").strip()
    if not raw_date:
        raw_date = date.today().isoformat()
    try:
        datetime.strptime(raw_date, "%Y-%m-%d")
    except ValueError:
        print("Дата должна быть в формате ГГГГ-ММ-ДД.")
        return
    cur = db.execute("INSERT INTO orders(customer_name, order_date) VALUES (?, ?)", (customer, raw_date))
    db.commit()
    print(f"Заказ №{cur.lastrowid} создан.")


def show_orders(db: sqlite3.Connection) -> None:
    rows = db.execute("""SELECT o.id, o.customer_name, o.order_date,
        COALESCE(SUM(oi.quantity * m.price), 0) AS total
        FROM orders o LEFT JOIN order_items oi ON oi.order_id=o.id
        LEFT JOIN menu m ON m.id=oi.menu_id GROUP BY o.id ORDER BY o.id DESC""").fetchall()
    if not rows:
        print("Заказов пока нет.")
        return
    print("\nID  Клиент                   Дата        Сумма")
    print("-" * 52)
    for r in rows:
        print(f"{r['id']:<3} {r['customer_name']:<24} {r['order_date']:<11} {r['total']:>8.2f}")


def add_item(db: sqlite3.Connection) -> None:
    show_orders(db)
    order_id = ask_int("Номер заказа: ")
    if not db.execute("SELECT 1 FROM orders WHERE id=?", (order_id,)).fetchone():
        print("Заказ не найден.")
        return
    show_menu(db)
    menu_id = ask_int("ID блюда: ")
    if not db.execute("SELECT 1 FROM menu WHERE id=?", (menu_id,)).fetchone():
        print("Блюдо не найдено.")
        return
    quantity = ask_int("Количество: ")
    try:
        db.execute("""INSERT INTO order_items(order_id, menu_id, quantity) VALUES (?, ?, ?)
            ON CONFLICT(order_id, menu_id) DO UPDATE SET quantity=quantity+excluded.quantity""",
                   (order_id, menu_id, quantity))
        db.commit()
        print("Позиция добавлена.")
    except sqlite3.IntegrityError as exc:
        print(f"Не удалось добавить позицию: {exc}")


def show_items(db: sqlite3.Connection) -> None:
    rows = db.execute("""SELECT oi.id, oi.order_id, m.name, oi.quantity, m.price,
        oi.quantity*m.price AS subtotal FROM order_items oi JOIN menu m ON m.id=oi.menu_id
        ORDER BY oi.order_id, oi.id""").fetchall()
    if not rows:
        print("Позиции заказов пока отсутствуют.")
        return
    print("\nID  Заказ  Блюдо                         Кол-во  Цена     Сумма")
    print("-" * 73)
    for r in rows:
        print(f"{r['id']:<3} {r['order_id']:<6} {r['name']:<29} {r['quantity']:>6} {r['price']:>7.2f} {r['subtotal']:>8.2f}")


def delete_order(db: sqlite3.Connection) -> None:
    show_orders(db)
    order_id = ask_int("Номер заказа для удаления: ")
    cur = db.execute("DELETE FROM orders WHERE id=?", (order_id,))
    db.commit()
    print("Заказ и все его позиции удалены." if cur.rowcount else "Заказ не найден.")


def main() -> None:
    with connect() as db:
        initialize(db)
        actions = {
            "1": ("Добавить блюдо", add_dish), "2": ("Показать меню", show_menu),
            "3": ("Добавить заказ", add_order), "4": ("Показать заказы", show_orders),
            "5": ("Добавить позицию в заказ", add_item), "6": ("Показать позиции", show_items),
            "7": ("Удалить заказ", delete_order),
        }
        while True:
            print("\n=== Система заказов McDonald's ===")
            for key, (label, _) in actions.items():
                print(f"{key}) {label}")
            print("8) Выход")
            choice = input("Выберите пункт: ").strip()
            if choice == "8":
                print("До свидания!")
                break
            action = actions.get(choice)
            if action:
                try:
                    action[1](db)
                except (sqlite3.Error, EOFError) as exc:
                    print(f"Ошибка: {exc}")
            else:
                print("Выберите пункт от 1 до 8.")


if __name__ == "__main__":
    main()
