import pytest
from sqlalchemy import func, select

from src.exceptions import InvalidStatusTransitionError, NotFoundError, ValidationError
from src.models import Customer, Order, OrderItem
from src.services.customer_service import deactivate_customer, get_active_customers
from src.services.order_service import (
    create_order_with_items,
    delete_pending_order,
    update_order_status,
)


def test_soft_delete_sets_deleted_at(db_session, customer):
    deactivate_customer(db_session, customer.id)

    assert customer.deleted_at is not None
    assert db_session.get(Customer, customer.id) is not None


def test_soft_deleted_customer_hidden_from_active_list(db_session, customer):
    assert customer.id in [c.id for c in get_active_customers(db_session)]

    deactivate_customer(db_session, customer.id)

    assert customer.id not in [c.id for c in get_active_customers(db_session)]


def test_soft_deleted_customer_cannot_order(db_session, customer, make_product):
    product = make_product("D1", "10.00", stock=5)
    deactivate_customer(db_session, customer.id)

    with pytest.raises(NotFoundError):
        create_order_with_items(
            db_session, customer.id, [{"product_id": product.id, "quantity": 1}]
        )


def test_cannot_deactivate_twice(db_session, customer):
    deactivate_customer(db_session, customer.id)
    with pytest.raises(NotFoundError):
        deactivate_customer(db_session, customer.id)


def test_cannot_deactivate_with_pending_order(db_session, customer, make_product):
    product = make_product("D2", "10.00", stock=5)
    create_order_with_items(
        db_session, customer.id, [{"product_id": product.id, "quantity": 1}]
    )

    with pytest.raises(ValidationError):
        deactivate_customer(db_session, customer.id)


def test_hard_delete_removes_order_and_items(db_session, customer, make_product):
    product = make_product("D3", "10.00", stock=5)
    order = create_order_with_items(
        db_session, customer.id, [{"product_id": product.id, "quantity": 2}]
    )
    order_id = order.id

    delete_pending_order(db_session, order_id)
    db_session.expire_all()

    assert db_session.get(Order, order_id) is None
    items = db_session.scalar(
        select(func.count()).select_from(OrderItem).where(OrderItem.order_id == order_id)
    )
    assert items == 0
    assert product.stock == 5


def test_cannot_hard_delete_completed_order(db_session, customer, make_product):
    product = make_product("D4", "10.00", stock=5)
    order = create_order_with_items(
        db_session, customer.id, [{"product_id": product.id, "quantity": 1}]
    )
    update_order_status(db_session, order.id, "completed")

    with pytest.raises(InvalidStatusTransitionError):
        delete_pending_order(db_session, order.id)


def test_hard_delete_unknown_order(db_session):
    with pytest.raises(NotFoundError):
        delete_pending_order(db_session, 999999)