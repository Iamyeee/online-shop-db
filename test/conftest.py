import os
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from src.models import Category, Customer, Product


@pytest.fixture(scope="session")
def engine():
    engine = create_engine(os.environ["TEST_DATABASE_URL"])
    yield engine
    engine.dispose()


@pytest.fixture
def db_session(engine):
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def category(db_session):
    obj = Category(name="Test category")
    db_session.add(obj)
    db_session.flush()
    return obj


@pytest.fixture
def customer(db_session):
    obj = Customer(name="Test User", email="test.user@example.com")
    db_session.add(obj)
    db_session.flush()
    return obj


@pytest.fixture
def make_product(db_session, category):
    def _make(name="Item", price="100.00", stock=10):
        obj = Product(
            name=name, category_id=category.id, price=Decimal(price), stock=stock
        )
        db_session.add(obj)
        db_session.flush()
        return obj

    return _make