from sqlalchemy import select
from sqlalchemy.orm import Session

from src.models import Product


def get_products_by_category(
    session: Session, category_id: int, limit: int = 20, offset: int = 0
) -> list[Product]:
    stmt = (
        select(Product)
        .where(Product.category_id == category_id)
        .order_by(Product.price.desc(), Product.id)
        .limit(limit)
        .offset(offset)
    )
    return list(session.scalars(stmt))


def search_products(
    session: Session, term: str, limit: int = 20, offset: int = 0
) -> list[Product]:
    escaped = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    stmt = (
        select(Product)
        .where(Product.name.ilike(f"%{escaped}%", escape="\\"))
        .order_by(Product.name, Product.id)
        .limit(limit)
        .offset(offset)
    )
    return list(session.scalars(stmt))