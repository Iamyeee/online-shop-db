-- 001: начальная схема интернет-магазина (3НФ)

CREATE TABLE customers (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(100) NOT NULL,
    email       VARCHAR(255) NOT NULL UNIQUE,
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    deleted_at  TIMESTAMPTZ  NULL
);

CREATE TABLE categories (
    id    SERIAL PRIMARY KEY,
    name  VARCHAR(100) NOT NULL UNIQUE
);

CREATE TABLE products (
    id           SERIAL PRIMARY KEY,
    name         VARCHAR(200)  NOT NULL,
    category_id  INTEGER       NOT NULL
                 REFERENCES categories(id) ON DELETE RESTRICT,
    price        NUMERIC(10,2) NOT NULL CHECK (price >= 0),
    stock        INTEGER       NOT NULL DEFAULT 0 CHECK (stock >= 0),
    version      INTEGER       NOT NULL DEFAULT 1,
    created_at   TIMESTAMPTZ   NOT NULL DEFAULT NOW()
);

CREATE TABLE orders (
    id           SERIAL PRIMARY KEY,
    customer_id  INTEGER     NOT NULL
                 REFERENCES customers(id) ON DELETE RESTRICT,
    status       VARCHAR(20) NOT NULL DEFAULT 'pending'
                 CHECK (status IN ('pending', 'completed', 'cancelled')),
    created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE order_items (
    id          SERIAL PRIMARY KEY,
    order_id    INTEGER       NOT NULL
                REFERENCES orders(id) ON DELETE CASCADE,
    product_id  INTEGER       NOT NULL
                REFERENCES products(id) ON DELETE RESTRICT,
    quantity    INTEGER       NOT NULL CHECK (quantity > 0),
    price       NUMERIC(10,2) NOT NULL CHECK (price >= 0),
    UNIQUE (order_id, product_id)
);

CREATE TABLE price_history (
    id          SERIAL PRIMARY KEY,
    product_id  INTEGER       NOT NULL
                REFERENCES products(id) ON DELETE CASCADE,
    old_price   NUMERIC(10,2) NOT NULL CHECK (old_price >= 0),
    new_price   NUMERIC(10,2) NOT NULL CHECK (new_price >= 0),
    changed_at  TIMESTAMPTZ   NOT NULL DEFAULT NOW()
);