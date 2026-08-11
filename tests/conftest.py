"""
Pytest Configuration & Shared Fixtures
======================================
Data Engineering Concept: Unit Testing & In-Memory Test Fixtures
-----------------------------------------------------------------
In data pipeline testing:
1. We avoid mutating real database tables during automated tests.
2. We create temporary directories (`tmp_path`) for sample raw files.
3. We use SQLite in-memory databases (`sqlite:///:memory:`) to test SQLAlchemy models
   and table loads in isolation without needing a live PostgreSQL server running.
"""

import pytest
import pandas as pd
from sqlalchemy import create_engine
from etl_pipeline.database.models import Base


@pytest.fixture
def tmp_raw_dir(tmp_path):
    """
    Creates a temporary directory populated with test CSV files.
    """
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()

    # Sample Customers CSV
    customers_csv = raw_dir / "customers.csv"
    customers_csv.write_text(
        "customer_id,name,email,join_date,city\n"
        "101, Alice Smith ,ALICE@EXAMPLE.COM,2023-01-15,New York\n"
        "102,Bob Johnson,bob@example.com,2023-02-20,Los Angeles\n"
        "101, Alice Smith ,ALICE@EXAMPLE.COM,2023-01-15,New York\n"  # Duplicate
        "103,Charlie,charlie@example.com,invalid-date,\n",
        encoding="utf-8"
    )

    # Sample Products CSV
    products_csv = raw_dir / "products.csv"
    products_csv.write_text(
        "product_id,product_name,category,unit_price\n"
        "201,Laptop,Electronics,1200.00\n"
        "202,Mouse,Electronics,25.00\n"
        "203,Keyboard,Accessories,-10.00\n",  # Invalid price
        encoding="utf-8"
    )

    # Sample Orders CSV
    orders_csv = raw_dir / "orders.csv"
    orders_csv.write_text(
        "order_id,customer_id,product_id,quantity,unit_price,order_date\n"
        "5001,101,201,1,1200.00,2024-01-10\n"
        "5002,102,202,2,25.00,2024-01-12\n"
        "5003,9999,201,1,1200.00,2024-01-15\n",  # Orphan FK customer 9999
        encoding="utf-8"
    )

    return raw_dir


@pytest.fixture
def in_memory_db_engine():
    """
    Creates an isolated SQLite in-memory database engine for testing loads.
    """
    engine = create_engine("sqlite:///:memory:", echo=False)
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()
