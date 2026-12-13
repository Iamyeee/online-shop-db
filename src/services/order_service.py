from sqlalchemy import select
from sqlalchemy.orm import Session

from src.exceptions import (
    InsufficientStockError,
    InvalidStatusTransitionError,
    NotFoundError,
)
from src.models import Customer, Order, OrderItem, Product
from src.services.validators import validate_items

ALLOWED_TRANSITIONS = {
    "pending": {"completed", "cancelled"},
    "completed": set(),
    "cancelled": set(),
}


def create_order_with_items(session: Session, customer_id: int, items: list[dict]) -> Order:
    items = validate_items(items)

    customer = session.get(Customer, customer_id)
    if customer is None or customer.deleted_at is not None:
        raise NotFoundError(f"клієнта {customer_id} не знайдено")

    product_ids = sorted(item["product_id"] for item in items)
    products = session.scalars(
        select(Product)
        .where(Product.id.in_(product_ids))
        .order_by(Product.id)
        .with_for_update()
    ).all()
    by_id = {p.id: p for p in products}

    missing = set(product_ids) - set(by_id)
    if missing:
        raise NotFoundError(f"товари не знайдено: {sorted(missing)}")

    for item in items:
        product = by_id[item["product_id"]]
        if product.stock < item["quantity"]:
            raise InsufficientStockError(
                f"недостатньо товару '{product.name}': "
                f"запрошено {item['quantity']}, доступно {product.stock}"
            )

    order = Order(customer_id=customer_id, status="pending")
    for item in items:
        product = by_id[item["product_id"]]
        product.stock -= item["quantity"]
        order.items.append(
            OrderItem(
                product_id=product.id,
                quantity=item["quantity"],
                price=product.price,
            )
        )
    session.add(order)
    session.flush()
    return order


def update_order_status(session: Session, order_id: int, new_status: str) -> Order:
    order = session.scalars(
        select(Order).where(Order.id == order_id).with_for_update()
    ).one_or_none()
    if order is None:
        raise NotFoundError(f"замовлення {order_id} не знайдено")

    if new_status not in ALLOWED_TRANSITIONS.get(order.status, set()):
        raise InvalidStatusTransitionError(
            f"неможливо змінити статус замовлення {order_id} "
            f"з '{order.status}' на '{new_status}'"
        )

    if new_status == "cancelled":
        product_ids = sorted(item.product_id for item in order.items)
        products = session.scalars(
            select(Product)
            .where(Product.id.in_(product_ids))
            .order_by(Product.id)
            .with_for_update()
        ).all()
        by_id = {p.id: p for p in products}
        for item in order.items:
            by_id[item.product_id].stock += item.quantity

    order.status = new_status
    session.flush()
    return order


def delete_pending_order(session: Session, order_id: int) -> None:
    order = session.scalars(
        select(Order).where(Order.id == order_id).with_for_update()
    ).one_or_none()
    if order is None:
        raise NotFoundError(f"замовлення {order_id} не знайдено")
    if order.status != "pending":
        raise InvalidStatusTransitionError(
            f"можна видаляти лише замовлення в статусі pending, "
            f"замовлення {order_id} має статус '{order.status}'"
        )

    product_ids = sorted(item.product_id for item in order.items)
    products = session.scalars(
        select(Product)
        .where(Product.id.in_(product_ids))
        .order_by(Product.id)
        .with_for_update()
    ).all()
    by_id = {p.id: p for p in products}
    for item in order.items:
        by_id[item.product_id].stock += item.quantity

    session.delete(order)
    session.flush()