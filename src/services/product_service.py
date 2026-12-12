from decimal import Decimal, InvalidOperation

from sqlalchemy import update
from sqlalchemy.orm import Session

from src.exceptions import ConcurrentUpdateError, NotFoundError, ValidationError
from src.models import PriceHistory, Product


def change_product_price(
    session: Session, product_id: int, new_price, expected_version: int
) -> Product:
    try:
        new_price = Decimal(str(new_price))
    except InvalidOperation:
        raise ValidationError("price must be a number")
    if new_price < 0:
        raise ValidationError("price must not be negative")

    product = session.get(Product, product_id)
    if product is None:
        raise NotFoundError(f"product {product_id} not found")
    if product.price == new_price:
        raise ValidationError("new price is equal to the current price")

    old_price = product.price
    result = session.execute(
        update(Product)
        .where(Product.id == product_id, Product.version == expected_version)
        .values(price=new_price, version=Product.version + 1)
    )
    if result.rowcount == 0:
        raise ConcurrentUpdateError(
            f"product {product_id} was changed by someone else, reload and retry"
        )

    session.add(
        PriceHistory(product_id=product_id, old_price=old_price, new_price=new_price)
    )
    session.flush()
    session.refresh(product)
    return product