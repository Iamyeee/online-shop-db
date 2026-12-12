INSERT INTO categories (name) VALUES
    ('Electronics'),
    ('Books'),
    ('Home'),
    ('Sport');

INSERT INTO customers (name, email) VALUES
    ('Anna Koval', 'anna@example.com'),
    ('Oleg Shevchenko', 'oleg@example.com'),
    ('Maria Bondar', 'maria@example.com'),
    ('Ivan Melnyk', 'ivan@example.com'),
    ('Kateryna Lysenko', 'kateryna@example.com'),
    ('Dmytro Tkachenko', 'dmytro@example.com');

INSERT INTO products (name, category_id, price, stock) VALUES
    ('Smartphone X', 1, 12000.00, 50),
    ('Wireless Headphones', 1, 2500.00, 100),
    ('Laptop Pro 15', 1, 38000.00, 20),
    ('SQL for Beginners', 2, 450.00, 200),
    ('Python Cookbook', 2, 700.00, 150),
    ('Database Design', 2, 650.00, 80),
    ('Coffee Maker', 3, 1800.00, 60),
    ('Desk Lamp', 3, 600.00, 120),
    ('Yoga Mat', 4, 500.00, 90),
    ('Dumbbell Set', 4, 1500.00, 40);

INSERT INTO orders (customer_id, status, created_at) VALUES
    (1, 'completed', '2026-08-05 10:00:00+00'),
    (1, 'completed', '2026-09-12 14:30:00+00'),
    (2, 'completed', '2026-09-20 09:15:00+00'),
    (3, 'completed', '2026-10-03 16:45:00+00'),
    (3, 'completed', '2026-10-18 11:20:00+00'),
    (4, 'completed', '2026-10-25 13:00:00+00'),
    (5, 'completed', '2026-11-02 10:30:00+00'),
    (1, 'completed', '2026-11-10 15:00:00+00'),
    (2, 'completed', '2026-11-15 12:00:00+00'),
    (3, 'completed', '2026-11-22 17:10:00+00'),
    (1, 'completed', '2026-11-28 09:40:00+00'),
    (4, 'cancelled', '2026-11-05 14:00:00+00'),
    (6, 'pending',   '2026-12-01 10:00:00+00'),
    (5, 'pending',   '2026-12-05 18:20:00+00');

INSERT INTO order_items (order_id, product_id, quantity, price) VALUES
    (1, 1, 1, 12000.00),
    (1, 2, 1, 2500.00),
    (2, 4, 2, 450.00),
    (2, 5, 1, 700.00),
    (3, 3, 1, 38000.00),
    (4, 7, 1, 1800.00),
    (4, 8, 2, 600.00),
    (5, 9, 2, 500.00),
    (5, 10, 1, 1500.00),
    (6, 2, 2, 2500.00),
    (7, 6, 1, 650.00),
    (7, 4, 1, 450.00),
    (8, 1, 1, 12000.00),
    (8, 5, 2, 700.00),
    (9, 7, 1, 1800.00),
    (9, 9, 1, 500.00),
    (10, 4, 3, 450.00),
    (10, 6, 2, 650.00),
    (11, 2, 1, 2500.00),
    (11, 10, 1, 1500.00),
    (12, 3, 1, 38000.00),
    (13, 8, 1, 600.00),
    (14, 5, 1, 700.00);