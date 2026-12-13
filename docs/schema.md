# Схема бази даних

## ER-діаграма

```mermaid
erDiagram
    customers ||--o{ orders : "робить"
    orders ||--|{ order_items : "містить"
    products ||--o{ order_items : "продається в"
    categories ||--o{ products : "групує"
    products ||--o{ price_history : "має історію цін"

    customers {
        int id PK
        varchar name
        varchar email UK
        timestamptz created_at
        timestamptz deleted_at
    }
    categories {
        int id PK
        varchar name UK
    }
    products {
        int id PK
        varchar name
        int category_id FK
        numeric price
        int stock
        int version
        timestamptz created_at
    }
    orders {
        int id PK
        int customer_id FK
        varchar status
        timestamptz created_at
    }
    order_items {
        int id PK
        int order_id FK
        int product_id FK
        int quantity
        numeric price
    }
    price_history {
        int id PK
        int product_id FK
        numeric old_price
        numeric new_price
        timestamptz changed_at
    }
```

## Опис таблиць

### Таблиця: `customers`

Призначення: клієнти магазину. Підтримує м'яке видалення.

| Стовпець | Тип | Обмеження | Опис |
|----------|-----|-----------|------|
| id | SERIAL | PRIMARY KEY | Ідентифікатор клієнта |
| name | VARCHAR(100) | NOT NULL | Ім'я |
| email | VARCHAR(255) | UNIQUE, NOT NULL | Email |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT NOW() | Час створення |
| deleted_at | TIMESTAMPTZ | NULL | Мітка м'якого видалення |

Зв'язки: один до багатьох з `orders`.

### Таблиця: `categories`

Призначення: категорії товарів.

| Стовпець | Тип | Обмеження | Опис |
|----------|-----|-----------|------|
| id | SERIAL | PRIMARY KEY | Ідентифікатор категорії |
| name | VARCHAR(100) | UNIQUE, NOT NULL | Назва |

Зв'язки: один до багатьох з `products`.

### Таблиця: `products`

Призначення: товари, їх ціна та залишок на складі.

| Стовпець | Тип | Обмеження | Опис |
|----------|-----|-----------|------|
| id | SERIAL | PRIMARY KEY | Ідентифікатор товару |
| name | VARCHAR(200) | NOT NULL | Назва |
| category_id | INTEGER | FK → categories(id), ON DELETE RESTRICT, NOT NULL | Категорія |
| price | NUMERIC(10,2) | NOT NULL, CHECK (price >= 0) | Поточна ціна |
| stock | INTEGER | NOT NULL, DEFAULT 0, CHECK (stock >= 0) | Залишок на складі |
| version | INTEGER | NOT NULL, DEFAULT 1 | Версія для оптимістичного блокування |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT NOW() | Час створення |

Індекси: `idx_products_category_id` на `category_id`.

### Таблиця: `orders`

Призначення: замовлення клієнтів.

| Стовпець | Тип | Обмеження | Опис |
|----------|-----|-----------|------|
| id | SERIAL | PRIMARY KEY | Ідентифікатор замовлення |
| customer_id | INTEGER | FK → customers(id), ON DELETE RESTRICT, NOT NULL | Клієнт |
| status | VARCHAR(20) | NOT NULL, DEFAULT 'pending', CHECK IN ('pending','completed','cancelled') | Статус |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT NOW() | Час створення |

Індекси: `idx_orders_customer_id`, `idx_orders_created_at`.

### Таблиця: `order_items`

Призначення: позиції замовлення. Ціна фіксується на момент покупки.

| Стовпець | Тип | Обмеження | Опис |
|----------|-----|-----------|------|
| id | SERIAL | PRIMARY KEY | Ідентифікатор позиції |
| order_id | INTEGER | FK → orders(id), ON DELETE CASCADE, NOT NULL | Замовлення |
| product_id | INTEGER | FK → products(id), ON DELETE RESTRICT, NOT NULL | Товар |
| quantity | INTEGER | NOT NULL, CHECK (quantity > 0) | Кількість |
| price | NUMERIC(10,2) | NOT NULL, CHECK (price >= 0) | Ціна на момент покупки |

Додатково: `UNIQUE (order_id, product_id)`. Індекс: `idx_order_items_product_id`.

### Таблиця: `price_history`

Призначення: історія змін цін товарів.

| Стовпець | Тип | Обмеження | Опис |
|----------|-----|-----------|------|
| id | SERIAL | PRIMARY KEY | Ідентифікатор запису |
| product_id | INTEGER | FK → products(id), ON DELETE CASCADE, NOT NULL | Товар |
| old_price | NUMERIC(10,2) | NOT NULL, CHECK (old_price >= 0) | Стара ціна |
| new_price | NUMERIC(10,2) | NOT NULL, CHECK (new_price >= 0) | Нова ціна |
| changed_at | TIMESTAMPTZ | NOT NULL, DEFAULT NOW() | Час зміни |

Індекси: `idx_price_history_product_id`.

## Рішення щодо дизайну

**Чому така структура.** Кожна таблиця описує одну сутність: клієнти, категорії, товари, замовлення, позиції замовлень, історія цін. Зв'язок «замовлення — товари» багато-до-багатьох реалізований через `order_items`.

**Нормалізація.** Схема в 3НФ: усі стовпці залежать лише від первинного ключа своєї таблиці, назва категорії не дублюється в товарах, дані клієнта не дублюються в замовленнях.

**Компроміси.**
- `order_items.price` дублює `products.price` свідомо: це ціна на момент покупки, інакше зміна ціни товару переписала б історію замовлень.
- М'яке видалення клієнтів (`deleted_at`) зберігає історію замовлень для аналітики, тому фільтр `deleted_at IS NULL` потрібен у звичайних запитах.
- Поле `version` у `products` потрібне для оптимістичного блокування при зміні ціни.

**Видалення і цілісність.** `ON DELETE CASCADE` лише там, де дочірні дані не мають сенсу без батьківських (`order_items` без замовлення, `price_history` без товару). Решта зовнішніх ключів `RESTRICT`: не можна видалити клієнта, категорію або товар, на які є посилання.

**Стратегія індексування.** PostgreSQL автоматично створює індекси для PRIMARY KEY і UNIQUE, але не для зовнішніх ключів. Тому додані індекси на `category_id`, `customer_id`, `product_id` (прискорюють JOIN і фільтри) та на `orders.created_at` (звіти за місяцями).