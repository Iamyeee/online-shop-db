from src.repositories.order_repo import get_orders_by_status
from src.repositories.product_repo import get_products_by_category, search_products
from src.services.order_service import create_order_with_items


def test_products_sorted_by_price_desc_and_paginated(db_session, category, make_product):
    make_product("Sel A", "10.00")
    make_product("Sel B", "30.00")
    make_product("Sel C", "20.00")

    page1 = get_products_by_category(db_session, category.id, limit=2, offset=0)
    page2 = get_products_by_category(db_session, category.id, limit=2, offset=2)

    assert [p.name for p in page1] == ["Sel B", "Sel C"]
    assert [p.name for p in page2] == ["Sel A"]


def test_search_is_case_insensitive(db_session, make_product):
    make_product("Zeta Widget", "10.00")
    make_product("zeta gadget", "10.00")
    make_product("Other Thing", "10.00")

    names = [p.name for p in search_products(db_session, "ZETA")]

    assert sorted(names) == ["Zeta Widget", "zeta gadget"]


def test_search_escapes_wildcards(db_session, make_product):
    make_product("Plain Item", "10.00")

    assert search_products(db_session, "%") == []
    assert search_products(db_session, "_") == []


def test_orders_by_status_joined_with_customer(db_session, customer, make_product):
    product = make_product("Sel D", "10.00", stock=5)
    order = create_order_with_items(
        db_session, customer.id, [{"product_id": product.id, "quantity": 1}]
    )

    rows = get_orders_by_status(db_session, "pending", limit=1000)
    mine = [r for r in rows if r.id == order.id]

    assert len(mine) == 1
    assert mine[0].customer_name == "Test User"
    assert mine[0].customer_email == "test.user@example.com"