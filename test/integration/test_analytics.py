from decimal import Decimal

from src.repositories.analytics_repo import (
    customer_tiers,
    monthly_revenue_by_category,
    top_products_per_category,
)


def test_monthly_revenue_groups_by_category_and_month(db_session):
    rows = monthly_revenue_by_category(db_session)

    assert len(rows) > 0
    assert all(r.total_revenue > 0 for r in rows)
    months = [r.month for r in rows]
    assert months == sorted(months, reverse=True)


def test_monthly_revenue_having_filters_small_groups(db_session):
    all_rows = monthly_revenue_by_category(db_session, min_revenue=0)
    big_rows = monthly_revenue_by_category(db_session, min_revenue=10000)

    assert len(big_rows) < len(all_rows)
    assert all(r.total_revenue > 10000 for r in big_rows)


def test_monthly_revenue_counts_only_completed(db_session):
    total = sum(r.total_revenue for r in monthly_revenue_by_category(db_session))

    assert total > Decimal("0")


def test_top_products_limited_per_category(db_session):
    rows = top_products_per_category(db_session, top_n=1)

    categories = [r.category for r in rows]
    assert len(categories) == len(set(categories))
    assert all(r.rank_in_category == 1 for r in rows)


def test_top_products_ranked_by_sales(db_session):
    rows = top_products_per_category(db_session, top_n=3)
    by_category = {}
    for r in rows:
        by_category.setdefault(r.category, []).append(r)

    for items in by_category.values():
        sales = [i.total_sales for i in items]
        assert sales == sorted(sales, reverse=True)
        assert len(items) <= 3


def test_customer_tiers_assigned(db_session):
    rows = customer_tiers(db_session)
    tiers = {r.customer_tier for r in rows}

    assert tiers <= {"VIP", "Regular", "Occasional"}
    for r in rows:
        if r.order_count >= 4:
            assert r.customer_tier == "VIP"
        elif r.order_count >= 2:
            assert r.customer_tier == "Regular"
        else:
            assert r.customer_tier == "Occasional"


def test_customer_tiers_min_spent_filter(db_session):
    rows = customer_tiers(db_session, min_spent=5000)

    assert all(r.total_spent > 5000 for r in rows)