# Складні запити

Усі три аналітичні запити лежать у `src/repositories/analytics_repo.py`. Значення передаються параметрами (`:min_revenue`, `:top_n`, `:min_spent`), тому SQL-ін'єкції неможливі.

## Запит 1: щомісячний дохід за категоріями

**Бізнес-питання:** який щомісячний дохід приносить кожна категорія товарів?

```sql
SELECT
    c.name AS category,
    DATE_TRUNC('month', o.created_at) AS month,
    COUNT(DISTINCT o.id) AS order_count,
    SUM(oi.quantity * oi.price) AS total_revenue
FROM orders o
JOIN order_items oi ON oi.order_id = o.id
JOIN products p ON p.id = oi.product_id
JOIN categories c ON c.id = p.category_id
WHERE o.status = 'completed'
GROUP BY c.name, DATE_TRUNC('month', o.created_at)
HAVING SUM(oi.quantity * oi.price) > :min_revenue
ORDER BY month DESC, total_revenue DESC
```

**Пояснення:**
- JOIN чотирьох таблиць: orders, order_items, products, categories.
- `WHERE` відбирає лише завершені замовлення (працює до групування).
- Групування за категорією та місяцем, `SUM` рахує дохід групи.
- `HAVING` відсікає групи з малим доходом (фільтр за агрегатом, після групування).
- Сортування: новіші місяці першими, всередині місяця за доходом.

**Приклад виводу:**

| category | month | order_count | total_revenue |
|----------|-------|-------------|---------------|
| Electronics | 2026-11 | 2 | 14500.00 |
| Books | 2026-11 | 3 | 5150.00 |
| Sport | 2026-11 | 2 | 2000.00 |
| Home | 2026-11 | 1 | 1800.00 |
| Electronics | 2026-10 | 1 | 5000.00 |

## Запит 2: топ-3 товари в кожній категорії

**Бізнес-питання:** які товари найуспішніші у своїй категорії?

```sql
WITH product_sales AS (
    SELECT
        p.id, p.name, p.category_id,
        SUM(oi.quantity * oi.price) AS total_sales,
        ROW_NUMBER() OVER (
            PARTITION BY p.category_id
            ORDER BY SUM(oi.quantity * oi.price) DESC, p.id
        ) AS rank_in_category
    FROM products p
    JOIN order_items oi ON oi.product_id = p.id
    JOIN orders o ON o.id = oi.order_id
    WHERE o.status = 'completed'
    GROUP BY p.id, p.name, p.category_id
)
SELECT ps.id, ps.name, c.name AS category, ps.total_sales, ps.rank_in_category
FROM product_sales ps
JOIN categories c ON c.id = ps.category_id
WHERE ps.rank_in_category <= :top_n
ORDER BY c.name, ps.rank_in_category
```

**Пояснення:**
- CTE `product_sales` рахує продажі кожного товару.
- Віконна функція `ROW_NUMBER() OVER (PARTITION BY category ...)` нумерує товари всередині кожної категорії за продажами.
- Зовнішній `WHERE rank_in_category <= :top_n` залишає топ-N.
- Другий ключ сортування `p.id` робить порядок стабільним при однакових сумах.

**Приклад виводу:**

| name | category | total_sales | rank |
|------|----------|-------------|------|
| SQL for Beginners | Books | 2700.00 | 1 |
| Python Cookbook | Books | 2100.00 | 2 |
| Database Design | Books | 1950.00 | 3 |
| Laptop Pro 15 | Electronics | 38000.00 | 1 |
| Smartphone X | Electronics | 24000.00 | 2 |

## Запит 3: сегментація клієнтів

**Бізнес-питання:** хто наші найцінніші клієнти і до якої групи вони належать?

```sql
WITH order_totals AS (
    SELECT o.id AS order_id, o.customer_id, o.created_at,
           SUM(oi.quantity * oi.price) AS order_total
    FROM orders o
    JOIN order_items oi ON oi.order_id = o.id
    WHERE o.status = 'completed'
    GROUP BY o.id, o.customer_id, o.created_at
),
customer_stats AS (
    SELECT c.id, c.name,
           COUNT(ot.order_id) AS order_count,
           SUM(ot.order_total) AS total_spent,
           AVG(ot.order_total) AS avg_order_value,
           MIN(ot.created_at) AS first_order,
           MAX(ot.created_at) AS last_order
    FROM customers c
    JOIN order_totals ot ON ot.customer_id = c.id
    WHERE c.deleted_at IS NULL
    GROUP BY c.id, c.name
)
SELECT id, name, order_count, total_spent,
       ROUND(avg_order_value, 2) AS avg_order_value,
       EXTRACT(DAY FROM (last_order - first_order)) AS customer_lifetime_days,
       CASE
           WHEN order_count >= 4 THEN 'VIP'
           WHEN order_count >= 2 THEN 'Regular'
           ELSE 'Occasional'
       END AS customer_tier
FROM customer_stats
WHERE total_spent > :min_spent
ORDER BY total_spent DESC, id
```

**Пояснення:**
- Перший CTE рахує суму кожного замовлення, другий збирає статистику по клієнту. Так середній чек рахується по замовленнях, а не по рядках позицій.
- `CASE` присвоює групу за кількістю замовлень (пороги 4 і 2 підібрані під демо-дані).
- Видалені (soft delete) клієнти не потрапляють у звіт.

**Приклад виводу:**

| name | orders | total_spent | avg_order | lifetime_days | tier |
|------|--------|-------------|-----------|---------------|------|
| Oleg Shevchenko | 2 | 40300.00 | 20150.00 | 56 | Regular |
| Anna Koval | 4 | 33500.00 | 8375.00 | 114 | VIP |
| Maria Bondar | 3 | 8150.00 | 2716.67 | 50 | Regular |
| Ivan Melnyk | 1 | 5000.00 | 5000.00 | 0 | Occasional |
| Kateryna Lysenko | 1 | 1100.00 | 1100.00 | 0 | Occasional |

## Який SQL виконують сценарії

Сценарії написані через SQLAlchemy ORM; нижче еквівалентний SQL.

**Створення замовлення** (`create_order_with_items`):

```sql
BEGIN;
SELECT * FROM customers WHERE id = :customer_id;
SELECT * FROM products WHERE id IN (...) ORDER BY id FOR UPDATE;
INSERT INTO orders (customer_id, status) VALUES (:customer_id, 'pending');
INSERT INTO order_items (order_id, product_id, quantity, price) VALUES (...);
UPDATE products SET stock = stock - :quantity WHERE id = :product_id;
COMMIT;  -- або ROLLBACK при будь-якій помилці
```

**Зміна статусу** (`update_order_status`):

```sql
BEGIN;
SELECT * FROM orders WHERE id = :order_id FOR UPDATE;
-- при скасуванні:
SELECT * FROM products WHERE id IN (...) ORDER BY id FOR UPDATE;
UPDATE products SET stock = stock + :quantity WHERE id = :product_id;
UPDATE orders SET status = :new_status WHERE id = :order_id;
COMMIT;
```

**Зміна ціни** (`change_product_price`, оптимістичне блокування):

```sql
UPDATE products
SET price = :new_price, version = version + 1
WHERE id = :product_id AND version = :expected_version;
-- 0 змінених рядків => ConcurrentUpdateError
INSERT INTO price_history (product_id, old_price, new_price) VALUES (...);
```

**М'яке видалення** (`deactivate_customer`):

```sql
SELECT * FROM customers WHERE id = :id FOR UPDATE;
SELECT count(*) FROM orders WHERE customer_id = :id AND status = 'pending';
UPDATE customers SET deleted_at = now() WHERE id = :id;
```

**Жорстке видалення** (`delete_pending_order`):

```sql
SELECT * FROM orders WHERE id = :id FOR UPDATE;
UPDATE products SET stock = stock + :quantity WHERE id = :product_id;
DELETE FROM orders WHERE id = :id;  -- order_items видаляються каскадом
```