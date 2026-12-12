from sqlalchemy import select
from sqlalchemy.orm import Session

from src.exceptions import InsufficientStockError, NotFoundError
from src.models import Customer, Order, OrderItem, Product
from src.services.validators import validate_items


def create_order_with_items(session: Session, customer_id: int, items: list[dict]) -> Order:
    items = validate_items(items)

    customer = session.get(Customer, customer_id)
    if customer is None or customer.deleted_at is not None:
        raise NotFoundError(f"customer {customer_id} not found")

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
        raise NotFoundError(f"products not found: {sorted(missing)}")

    for item in items:
        product = by_id[item["product_id"]]
        if product.stock < item["quantity"]:
            raise InsufficientStockError(
                f"not enough stock for '{product.name}': "
                f"requested {item['quantity']}, available {product.stock}"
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