import pytest
from sqlalchemy import select

from src.exceptions import (
    ConcurrentUpdateError,
    InvalidStatusTransitionError,
    NotFoundError,
    ValidationError,
)
from src.models import PriceHistory
from src.services.order_service import create_order_with_items, update_order_status
from src.services.product_service import change_product_price


def make_order(db_session, customer, product, quantity=2):
    return create_order_with_items(
        db_session, customer.id, [{"product_id": product.id, "quantity": quantity}]
    )


def test_cancel_returns_stock(db_session, customer, make_product):
    product = make_product("U1", "10.00", stock=5)
    order = make_order(db_session, customer, product, quantity=2)
    assert product.stock == 3

    update_order_status(db_session, order.id, "cancelled")

    assert order.status == "cancelled"
    assert product.stock == 5


def test_complete_keeps_stock(db_session, customer, make_product):
    product = make_product("U2", "10.00", stock=5)
    order = make_order(db_session, customer, product, quantity=2)

    update_order_status(db_session, order.id, "completed")

    assert order.status == "completed"
    assert product.stock == 3


def test_cannot_cancel_twice(db_session, customer, make_product):
    product = make_product("U3", "10.00", stock=5)
    order = make_order(db_session, customer, product, quantity=2)
    update_order_status(db_session, order.id, "cancelled")

    with pytest.raises(InvalidStatusTransitionError):
        update_order_status(db_session, order.id, "cancelled")

    assert product.stock == 5


def test_cannot_cancel_completed(db_session, customer, make_product):
    product = make_product("U4", "10.00", stock=5)
    order = make_order(db_session, customer, product)
    update_order_status(db_session, order.id, "completed")

    with pytest.raises(InvalidStatusTransitionError):
        update_order_status(db_session, order.id, "cancelled")


def test_update_unknown_order(db_session):
    with pytest.raises(NotFoundError):
        update_order_status(db_session, 999999, "completed")


def test_change_price_writes_history(db_session, make_product):
    product = make_product("P1", "10.00", stock=5)
    version = product.version

    change_product_price(db_session, product.id, "12.50", version)

    assert str(product.price) == "12.50"
    assert product.version == version + 1
    history = db_session.scalars(
        select(PriceHistory).where(PriceHistory.product_id == product.id)
    ).all()
    assert len(history) == 1
    assert str(history[0].old_price) == "10.00"
    assert str(history[0].new_price) == "12.50"


def test_change_price_stale_version(db_session, make_product):
    product = make_product("P2", "10.00", stock=5)
    stale_version = product.version
    change_product_price(db_session, product.id, "11.00", stale_version)

    with pytest.raises(ConcurrentUpdateError):
        change_product_price(db_session, product.id, "12.00", stale_version)


def test_change_price_negative(db_session, make_product):
    product = make_product("P3", "10.00", stock=5)
    with pytest.raises(ValidationError):
        change_product_price(db_session, product.id, "-1", product.version)


def test_change_price_unknown_product(db_session):
    with pytest.raises(NotFoundError):
        change_product_price(db_session, 999999, "5.00", 1)