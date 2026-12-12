from decimal import Decimal

import pytest

from src.exceptions import ValidationError
from src.services.validators import calculate_total, validate_items


def test_calculate_total():
    items = [
        {"price": "10.00", "quantity": 2},
        {"price": "15.50", "quantity": 1},
    ]
    assert calculate_total(items) == Decimal("35.50")


def test_validate_items_merges_duplicates():
    result = validate_items(
        [
            {"product_id": 1, "quantity": 2},
            {"product_id": 1, "quantity": 3},
        ]
    )
    assert result == [{"product_id": 1, "quantity": 5}]


def test_validate_items_rejects_bool():
    with pytest.raises(ValidationError):
        validate_items([{"product_id": True, "quantity": 1}])