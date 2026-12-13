from sqlalchemy import select
from sqlalchemy.orm import Session

from src.models import Customer, Order


def get_orders_by_status(
    session: Session, status: str = "pending", limit: int = 20, offset: int = 0
):
    stmt = (
        select(
            Order.id,
            Order.status,
            Order.created_at,
            Customer.name.label("customer_name"),
            Customer.email.label("customer_email"),
        )
        .join(Customer, Customer.id == Order.customer_id)
        .where(Order.status == status)
        .order_by(Order.created_at.desc(), Order.id)
        .limit(limit)
        .offset(offset)
    )
    return session.execute(stmt).all()