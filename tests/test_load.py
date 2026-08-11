"""
Unit Tests for Load Module
"""

import pandas as pd
from sqlalchemy import text
from etl_pipeline.load.loader import PostgresLoader


def test_load_customers(in_memory_db_engine):
    loader = PostgresLoader(engine=in_memory_db_engine)

    df_customers = pd.DataFrame([
        {"customer_id": 101, "name": "Alice Smith", "email": "alice@example.com", "join_date": pd.to_datetime("2023-01-15").date(), "city": "New York"},
        {"customer_id": 102, "name": "Bob Johnson", "email": "bob@example.com", "join_date": pd.to_datetime("2023-02-20").date(), "city": "Los Angeles"},
    ])

    inserted = loader.load_table(df_customers, table_name="customers", primary_key="customer_id")
    assert inserted == 2

    # Verify idempotency (second insert of same records should insert 0 rows)
    re_inserted = loader.load_table(df_customers, table_name="customers", primary_key="customer_id")
    assert re_inserted == 0

    # Query DB directly to verify row count
    with in_memory_db_engine.connect() as conn:
        count = conn.execute(text("SELECT count(*) FROM customers")).scalar()
        assert count == 2


def test_load_all_datasets(in_memory_db_engine):
    loader = PostgresLoader(engine=in_memory_db_engine)

    cleaned_datasets = {
        "customers": pd.DataFrame([
            {"customer_id": 101, "name": "Alice", "email": "alice@ex.com", "join_date": pd.to_datetime("2023-01-01").date(), "city": "NYC"}
        ]),
        "products": pd.DataFrame([
            {"product_id": 201, "product_name": "Laptop", "category": "Tech", "unit_price": 1000.00}
        ]),
        "orders": pd.DataFrame([
            {
                "order_id": 5001,
                "customer_id": 101,
                "product_id": 201,
                "quantity": 1,
                "unit_price": 1000.00,
                "total_price": 1000.00,
                "order_date": pd.to_datetime("2024-01-01").date(),
                "order_month": "2024-01",
                "status": "COMPLETED"
            }
        ])
    }

    inserted_metrics = loader.load_all(cleaned_datasets)
    assert inserted_metrics["customers"] == 1
    assert inserted_metrics["products"] == 1
    assert inserted_metrics["orders"] == 1
