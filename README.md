# Online Shop DB

Курсова робота з баз даних: backend-додаток інтернет-магазину на PostgreSQL з транзакційними сценаріями створення, оновлення та видалення, простими й аналітичними SQL-запитами.

## Предметна область

Інтернет-магазин: клієнти, категорії та товари, замовлення з позиціями, історія змін цін. Схема побудована в 3НФ, ціна на момент покупки зберігається в позиції замовлення.

## Команда

- Притков Єгор, група ІМ-54 (індивідуальна робота)

## Технологічний стек

- Python 3.12
- SQLAlchemy 2.0 (ORM і `text()` для аналітичних запитів)
- PostgreSQL 16
- pytest + pytest-cov
- Docker Compose

## Налаштування

1. Клонувати репозиторій:
   ```
   git clone https://github.com/Iamyeee/online-shop-db.git
   cd online-shop-db
   ```
2. Створити файл оточення:
   ```
   cp .env.example .env
   ```
3. Запустити сервіси:
   ```
   docker compose up -d --build
   ```
   
4. Застосувати міграції (схема, індекси, демо-дані) до основної та тестової баз:
   ```
   docker compose exec app python -m src.migrate
   docker compose exec app python -m src.migrate test
   ```

## Запуск тестів

Усі тести:

```
docker compose exec app python -m pytest -v
```

Конкретний файл:

```
docker compose exec app python -m pytest test/integration/test_order_creation.py -v
```

З покриттям:

```
docker compose exec app python -m pytest --cov=src --cov-report=term-missing
```

Поточний результат: 41 тест, усі проходять, покриття коду 86% (демо-скрипт виключено з підрахунку через `.coveragerc`).

## Демо

Скрипт показує всі сценарії на живій базі й наприкінці скасовує зміни (ROLLBACK):

```
docker compose exec app python -m src.demo
```

## Структура проєкту

```
migrations/        SQL-міграції (схема, індекси, демо-дані)
src/models/        ORM-моделі (6 таблиць)
src/services/      бізнес-логіка: створення, оновлення, видалення
src/repositories/  SELECT-запити та аналітика
src/db.py          підключення та session_scope (commit/rollback)
src/migrate.py     запуск міграцій
src/demo.py        демо-скрипт
src/exceptions.py  власні помилки
test/integration/  інтеграційні тести на тестовій БД
test/unit/         модульні тести
docs/              schema.md, queries.md
```

## Сценарії

| Тип | Функція | Суть |
|---|---|---|
| Створення | `create_order_with_items` | транзакція, `FOR UPDATE`, перевірка залишків, відкат при помилці |
| Оновлення | `update_order_status` | дозволені переходи, блокування рядка, повернення залишків при скасуванні |
| Оновлення | `change_product_price` | оптимістичне блокування за `version`, запис у `price_history` |
| Видалення (soft) | `deactivate_customer` | `deleted_at`, дані лишаються для аналітики |
| Видалення (hard) | `delete_pending_order` | фізичне видалення, позиції видаляються каскадом |

## Запити

- Прості: товари категорії з сортуванням і пагінацією, пошук `ILIKE`, замовлення за статусом з JOIN на клієнтів.
- Аналітичні: щомісячний дохід за категоріями, топ-3 товари в категорії, сегментація клієнтів (VIP / Regular / Occasional).

## Приклад використання

```python
from src.db import session_scope
from src.services.order_service import create_order_with_items

with session_scope() as session:
    order = create_order_with_items(
        session, customer_id=1, items=[{"product_id": 2, "quantity": 2}]
    )
    print(order.id, order.status)
```

Якщо всередині блоку `with` виникає помилка, транзакція відкочується автоматично.

## Документація

- [Схема БД](docs/schema.md)
- [Аналітичні запити](docs/queries.md)
- [Внески](CONTRIBUTIONS.md)