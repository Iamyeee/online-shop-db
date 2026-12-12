from decimal import Decimal

import pytest
from sqlalchemy import func, select

from src.exceptions import (
    InsufficientStockError,
    NotFoundError,
    ValidationError,
)
from src.models import Order, OrderItem
from src.services.order_service import create_order_with_items


def count_orders(session):
    return session.scalar(select(func.count()).select_from(Order))


def test_create_order_success(db_session, customer, make_product):
    p1 = make_product("A", "10.00", stock=5)
    p2 = make_product("B", "15.50", stock=3)

    order = create_order_with_items(
        db_session,
        customer.id,
        [
            {"product_id": p1.id, "quantity": 2},
            {"product_id": p2.id, "quantity": 1},
        ],
    )

    assert order.id is not None
    assert order.status == "pending"
    assert len(order.items) == 2
    assert p1.stock == 3
    assert p2.stock == 2


def test_order_item_stores_price_at_purchase(db_session, customer, make_product):
    product = make_product("C", "20.00", stock=5)
    order = create_order_with_items(
        db_session, customer.id, [{"product_id": product.id, "quantity": 1}]
    )
    product.price = Decimal("99.00")
    db_session.flush()

    assert order.items[0].price == Decimal("20.00")


def test_duplicate_products_are_merged(db_session, customer, make_product):
    product = make_product("D", "10.00", stock=10)
    order = create_order_with_items(
        db_session,
        customer.id,
        [
            {"product_id": product.id, "quantity": 2},
            {"product_id": product.id, "quantity": 3},
        ],
    )

    assert len(order.items) == 1
    assert order.items[0].quantity == 5
    assert product.stock == 5


def test_insufficient_stock_leaves_no_changes(db_session, customer, make_product):
    product = make_product("E", "10.00", stock=1)
    before = count_orders(db_session)

    with pytest.raises(InsufficientStockError):
        create_order_with_items(
            db_session, customer.id, [{"product_id": product.id, "quantity": 5}]
        )

    db_session.rollback()
    assert count_orders(db_session) == before
    assert db_session.scalar(select(func.count()).select_from(OrderItem).where(OrderItem.product_id == product.id)) == 0


def test_unknown_customer(db_session, make_product):
    product = make_product("F", "10.00", stock=5)
    with pytest.raises(NotFoundError):
        create_order_with_items(
            db_session, 999999, [{"product_id": product.id, "quantity": 1}]
        )


def test_unknown_product(db_session, customer):
    with pytest.raises(NotFoundError):
        create_order_with_items(
            db_session, customer.id, [{"product_id": 999999, "quantity": 1}]
        )


@pytest.mark.parametrize(
    "items",
    [
        [],
        [{"product_id": 1, "quantity": 0}],
        [{"product_id": 1, "quantity": -2}],
        [{"product_id": "x", "quantity": 1}],
    ],
)
def test_invalid_items(db_session, customer, items):
    with pytest.raises(ValidationError):
        create_order_with_items(db_session, customer.id, items)