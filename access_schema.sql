-- Microsoft Access: создавайте таблицы по отдельности в режиме SQL.
-- Access использует AUTOINCREMENT для авто-нумерации.
CREATE TABLE menu (
    id AUTOINCREMENT CONSTRAINT pk_menu PRIMARY KEY,
    name TEXT(100) NOT NULL,
    category TEXT(50) NOT NULL,
    price CURRENCY NOT NULL
);

CREATE TABLE orders (
    id AUTOINCREMENT CONSTRAINT pk_orders PRIMARY KEY,
    customer_name TEXT(100) NOT NULL,
    order_date DATETIME NOT NULL
);

CREATE TABLE order_items (
    id AUTOINCREMENT CONSTRAINT pk_order_items PRIMARY KEY,
    order_id LONG NOT NULL,
    menu_id LONG NOT NULL,
    quantity LONG NOT NULL
);

-- В Access откройте Конструктор схемы данных и создайте связи:
-- orders.id -> order_items.order_id, включить "Обеспечение целостности данных"
-- и "Каскадное удаление связанных записей".
-- menu.id -> order_items.menu_id, включить "Обеспечение целостности данных",
-- каскадное удаление НЕ включать (защита от удаления используемого блюда).
