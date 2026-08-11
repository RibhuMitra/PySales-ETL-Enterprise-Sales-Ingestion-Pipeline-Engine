"""
Unit Tests for Transform Module
"""

import pandas as pd
import pytest
from etl_pipeline.transform.transformer import DataTransformer


def test_clean_customers():
    transformer = DataTransformer()
    df_raw = pd.DataFrame([
        {"customer_id": "101", "name": " alice smith ", "email": "ALICE@EXAMPLE.COM", "join_date": "2023-01-15", "city": "New York"},
        {"customer_id": "101", "name": " alice smith ", "email": "ALICE@EXAMPLE.COM", "join_date": "2023-01-15", "city": "New York"},  # Duplicate
        {"customer_id": "102", "name": "Bob Johnson", "email": "bob@example.com", "join_date": "2023-02-20", "city": ""},  # Missing city
    ])

    cleaned_df = transformer.clean_customers(df_raw)
    assert len(cleaned_df) == 2
    assert cleaned_df.iloc[0]["name"] == "Alice Smith"
    assert cleaned_df.iloc[0]["email"] == "alice@example.com"
    assert cleaned_df.iloc[1]["city"] == "Unknown"


def test_clean_products():
    transformer = DataTransformer()
    df_raw = pd.DataFrame([
        {"product_id": "201", "product_name": "Laptop", "category": "Electronics", "unit_price": "1200.00"},
        {"product_id": "202", "product_name": "Mouse", "category": "", "unit_price": "-10.00"},  # Negative price
    ])

    cleaned_df = transformer.clean_products(df_raw)
    assert len(cleaned_df) == 1
    assert cleaned_df.iloc[0]["product_id"] == 201
    assert cleaned_df.iloc[0]["unit_price"] == 1200.00


def test_clean_orders_and_calculations():
    transformer = DataTransformer()
    df_raw = pd.DataFrame([
        {"order_id": "5001", "customer_id": "101", "product_id": "201", "quantity": "2", "unit_price": "100.00", "order_date": "2024-05-15"},
        {"order_id": "5002", "customer_id": "999", "product_id": "201", "quantity": "1", "unit_price": "100.00", "order_date": "2024-05-16"},  # Orphan customer
    ])

    valid_cust_ids = pd.Series([101])
    valid_prod_ids = pd.Series([201])

    cleaned_df = transformer.clean_orders(df_raw, valid_cust_ids, valid_prod_ids)

    assert len(cleaned_df) == 1
    row = cleaned_df.iloc[0]
    assert row["order_id"] == 5001
    assert row["total_price"] == 200.00  # 2 * 100
    assert row["order_month"] == "2024-05"
