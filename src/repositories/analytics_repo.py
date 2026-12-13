from sqlalchemy import text
from sqlalchemy.orm import Session

MONTHLY_REVENUE_SQL = text(
    """
    SELECT
        c.name AS category,
        DATE_TRUNC('month', o.created_at) AS month,
        COUNT(DISTINCT o.id) AS order_count,
        SUM(oi.quantity * oi.price) AS total_revenue
    FROM orders o
    JOIN order_items oi ON oi.order_id = o.id
    JOIN products p ON p.id = oi.product_id
    JOIN categories c ON c.id = p.category_id
    WHERE o.status = 'completed'
    GROUP BY c.name, DATE_TRUNC('month', o.created_at)
    HAVING SUM(oi.quantity * oi.price) > :min_revenue
    ORDER BY month DESC, total_revenue DESC
    """
)

TOP_PRODUCTS_SQL = text(
    """
    WITH product_sales AS (
        SELECT
            p.id,
            p.name,
            p.category_id,
            SUM(oi.quantity * oi.price) AS total_sales,
            ROW_NUMBER() OVER (
                PARTITION BY p.category_id
                ORDER BY SUM(oi.quantity * oi.price) DESC, p.id
            ) AS rank_in_category
        FROM products p
        JOIN order_items oi ON oi.product_id = p.id
        JOIN orders o ON o.id = oi.order_id
        WHERE o.status = 'completed'
        GROUP BY p.id, p.name, p.category_id
    )
    SELECT ps.id, ps.name, c.name AS category, ps.total_sales, ps.rank_in_category
    FROM product_sales ps
    JOIN categories c ON c.id = ps.category_id
    WHERE ps.rank_in_category <= :top_n
    ORDER BY c.name, ps.rank_in_category
    """
)

CUSTOMER_TIERS_SQL = text(
    """
    WITH order_totals AS (
        SELECT
            o.id AS order_id,
            o.customer_id,
            o.created_at,
            SUM(oi.quantity * oi.price) AS order_total
        FROM orders o
        JOIN order_items oi ON oi.order_id = o.id
        WHERE o.status = 'completed'
        GROUP BY o.id, o.customer_id, o.created_at
    ),
    customer_stats AS (
        SELECT
            c.id,
            c.name,
            COUNT(ot.order_id) AS order_count,
            SUM(ot.order_total) AS total_spent,
            AVG(ot.order_total) AS avg_order_value,
            MIN(ot.created_at) AS first_order,
            MAX(ot.created_at) AS last_order
        FROM customers c
        JOIN order_totals ot ON ot.customer_id = c.id
        WHERE c.deleted_at IS NULL
        GROUP BY c.id, c.name
    )
    SELECT
        id,
        name,
        order_count,
        total_spent,
        ROUND(avg_order_value, 2) AS avg_order_value,
        EXTRACT(DAY FROM (last_order - first_order)) AS customer_lifetime_days,
        CASE
            WHEN order_count >= 4 THEN 'VIP'
            WHEN order_count >= 2 THEN 'Regular'
            ELSE 'Occasional'
        END AS customer_tier
    FROM customer_stats
    WHERE total_spent > :min_spent
    ORDER BY total_spent DESC, id
    """
)


def monthly_revenue_by_category(session: Session, min_revenue: float = 0):
    return session.execute(MONTHLY_REVENUE_SQL, {"min_revenue": min_revenue}).all()


def top_products_per_category(session: Session, top_n: int = 3):
    return session.execute(TOP_PRODUCTS_SQL, {"top_n": top_n}).all()


def customer_tiers(session: Session, min_spent: float = 0):
    return session.execute(CUSTOMER_TIERS_SQL, {"min_spent": min_spent}).all()