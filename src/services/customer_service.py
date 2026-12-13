from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.exceptions import NotFoundError, ValidationError
from src.models import Customer, Order


def deactivate_customer(session: Session, customer_id: int) -> Customer:
    customer = session.scalars(
        select(Customer).where(Customer.id == customer_id).with_for_update()
    ).one_or_none()
    if customer is None or customer.deleted_at is not None:
        raise NotFoundError(f"клієнта {customer_id} не знайдено")

    pending = session.scalar(
        select(func.count())
        .select_from(Order)
        .where(Order.customer_id == customer_id, Order.status == "pending")
    )
    if pending:
        raise ValidationError(
            f"у клієнта {customer_id} є незавершені замовлення ({pending}), "
            f"спочатку скасуйте їх"
        )

    customer.deleted_at = func.now()
    session.flush()
    session.refresh(customer)
    return customer


def get_active_customers(session: Session) -> list[Customer]:
    return list(
        session.scalars(
            select(Customer).where(Customer.deleted_at.is_(None)).order_by(Customer.id)
        )
    )