from decimal import Decimal

from src.exceptions import ValidationError


def validate_items(items):
    if not items:
        raise ValidationError("замовлення має містити хоча б одну позицію")
    merged = {}
    for item in items:
        product_id = item.get("product_id")
        quantity = item.get("quantity")
        if not isinstance(product_id, int) or isinstance(product_id, bool):
            raise ValidationError("product_id має бути цілим числом")
        if not isinstance(quantity, int) or isinstance(quantity, bool) or quantity <= 0:
            raise ValidationError("quantity має бути додатним цілим числом")
        merged[product_id] = merged.get(product_id, 0) + quantity
    return [{"product_id": p, "quantity": q} for p, q in merged.items()]


def calculate_total(items):
    return sum(
        (Decimal(str(i["price"])) * i["quantity"] for i in items), Decimal("0")
    )