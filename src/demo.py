from decimal import Decimal

from sqlalchemy.orm import Session

from src.db import get_engine
from src.exceptions import InsufficientStockError, InvalidStatusTransitionError
from src.models import Category, Customer, Product
from src.repositories.analytics_repo import (
    customer_tiers,
    monthly_revenue_by_category,
    top_products_per_category,
)
from src.repositories.order_repo import get_orders_by_status
from src.repositories.product_repo import get_products_by_category, search_products
from src.services.customer_service import deactivate_customer
from src.services.order_service import (
    create_order_with_items,
    delete_pending_order,
    update_order_status,
)
from src.services.product_service import change_product_price


def title(text):
    print(f"\n=== {text} ===")


def main():
    session = Session(get_engine())
    try:
        category = Category(name="Демо-категорія")
        customer = Customer(name="Демо Користувач", email="demo.user@example.com")
        session.add_all([category, customer])
        session.flush()
        product = Product(
            name="Демо-товар", category_id=category.id, price=Decimal("100.00"), stock=5
        )
        session.add(product)
        session.flush()

        title("1. СТВОРЕННЯ: замовлення на 2 шт., склад 5 -> 3")
        order = create_order_with_items(
            session, customer.id, [{"product_id": product.id, "quantity": 2}]
        )
        print("замовлення", order.id, order.status, "залишок:", product.stock)

        title("2. СТВОРЕННЯ: нестача товару -> помилка, склад не змінюється")
        try:
            create_order_with_items(
                session, customer.id, [{"product_id": product.id, "quantity": 99}]
            )
        except InsufficientStockError as e:
            print("помилка:", e)
        print("залишок:", product.stock)

        title("3. ОНОВЛЕННЯ: скасування замовлення повертає товар на склад")
        update_order_status(session, order.id, "cancelled")
        print("статус:", order.status, "залишок:", product.stock)

        title("4. ОНОВЛЕННЯ: повторне скасування заборонене")
        try:
            update_order_status(session, order.id, "cancelled")
        except InvalidStatusTransitionError as e:
            print("помилка:", e)

        title("5. ОНОВЛЕННЯ: зміна ціни з історією та версією")
        change_product_price(session, product.id, "120.00", product.version)
        print("ціна:", product.price, "версія:", product.version)

        title("6. ВИДАЛЕННЯ (hard): видалення pending-замовлення")
        order2 = create_order_with_items(
            session, customer.id, [{"product_id": product.id, "quantity": 1}]
        )
        delete_pending_order(session, order2.id)
        print("видалено замовлення", order2.id, "залишок:", product.stock)

        title("7. ВИДАЛЕННЯ (soft): деактивація клієнта")
        deactivate_customer(session, customer.id)
        print("deleted_at:", customer.deleted_at)

        title("8. SELECT: товари категорії та пошук")
        print([p.name for p in get_products_by_category(session, product.category_id)])
        print([p.name for p in search_products(session, "демо")])
        print("замовлень у статусі pending:", len(get_orders_by_status(session, "pending")))

        title("9. АНАЛІТИКА")
        for row in monthly_revenue_by_category(session)[:3]:
            print(row)
        for row in top_products_per_category(session)[:3]:
            print(row)
        for row in customer_tiers(session)[:3]:
            print(row)
    finally:
        session.rollback()
        session.close()
        print("\nУсі зміни демо скасовано (ROLLBACK).")


if __name__ == "__main__":
    main()
