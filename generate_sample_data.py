"""
Sample Data Generator
=====================
Generates raw synthetic CSV datasets (`customers.csv`, `products.csv`, `orders.csv`)
containing intentional data anomalies to test and showcase the ETL cleaning engine:

Anomalies Injected:
1. Duplicate Records (identical & duplicate primary keys).
2. Missing Values (null/empty cities, missing categories, null join dates).
3. Incorrect & Malformed Dates (e.g., '2024-05-15', '15/05/2024', 'invalid-date').
4. Invalid Prices & Quantities (negative values, zero prices, string garbage).
5. Un-normalized Strings (spaces around emails, uppercase names).
6. Orphan Foreign Keys (orders referencing customer_id 9999).
"""

from pathlib import Path
import pandas as pd

from etl_pipeline.config.settings import settings
from etl_pipeline.utils.logger import logger


def generate_sample_csvs(output_dir: Path = None) -> None:
    """
    Creates raw sample CSV files in the raw data directory.

    Args:
        output_dir: Target output directory for raw CSV files.
    """
    target_dir = output_dir or settings.raw_data_path
    target_dir.mkdir(parents=True, exist_ok=True)

    logger.info(f"Generating realistic dirty sample CSV datasets in '{target_dir}'...")

    # 1. Customers Dataset (Includes duplicates, missing cities, untrimmed names/emails)
    customers_data = [
        {"customer_id": "101", "name": " Alice Smith ", "email": "ALICE@EXAMPLE.COM", "join_date": "2023-01-15", "city": "New York"},
        {"customer_id": "102", "name": "bob johnson", "email": "bob.johnson@example.com ", "join_date": "2023-02-20", "city": "Los Angeles"},
        {"customer_id": "103", "name": "Charlie Brown", "email": "charlie@example.com", "join_date": "2023-03-10", "city": ""},  # Missing city
        {"customer_id": "104", "name": "Diana Prince", "email": "diana@example.com", "join_date": "invalid-date", "city": "Chicago"},  # Invalid date
        {"customer_id": "101", "name": " Alice Smith ", "email": "ALICE@EXAMPLE.COM", "join_date": "2023-01-15", "city": "New York"},  # Exact Duplicate
        {"customer_id": "105", "name": "Evan Wright", "email": "evan@example.com", "join_date": "2023-05-01", "city": "Houston"},
        {"customer_id": "106", "name": "Fiona Gallagher", "email": "fiona@example.com", "join_date": "2023-06-12", "city": None},  # Null city
        {"customer_id": "107", "name": "George Clark", "email": "george@example.com", "join_date": "2023-07-22", "city": "Phoenix"},
        {"customer_id": "", "name": "Ghost User", "email": "ghost@example.com", "join_date": "2023-08-01", "city": "Miami"},  # Missing ID
    ]
    df_customers = pd.DataFrame(customers_data)
    customers_file = target_dir / "customers.csv"
    df_customers.to_csv(customers_file, index=False)
    logger.info(f"Generated raw customers file: {customers_file} ({len(df_customers)} rows)")

    # 2. Products Dataset (Includes invalid prices, duplicates, missing categories)
    products_data = [
        {"product_id": "201", "product_name": " Laptop Pro 15 ", "category": "Electronics", "unit_price": "1299.99"},
        {"product_id": "202", "product_name": "wireless mouse", "category": "electronics", "unit_price": "29.99"},
        {"product_id": "203", "product_name": "Mechanical Keyboard", "category": "", "unit_price": "89.50"},  # Missing category
        {"product_id": "204", "product_name": "USB-C Hub", "category": "Accessories", "unit_price": "-15.00"},  # Negative price
        {"product_id": "205", "product_name": "HD Monitor 27in", "category": "Monitors", "unit_price": "249.00"},
        {"product_id": "201", "product_name": " Laptop Pro 15 ", "category": "Electronics", "unit_price": "1299.99"},  # Duplicate
        {"product_id": "206", "product_name": "Ergonomic Chair", "category": "Furniture", "unit_price": "0.00"},  # Zero price
        {"product_id": "207", "product_name": "Standing Desk", "category": "Furniture", "unit_price": "450.00"},
    ]
    df_products = pd.DataFrame(products_data)
    products_file = target_dir / "products.csv"
    df_products.to_csv(products_file, index=False)
    logger.info(f"Generated raw products file: {products_file} ({len(df_products)} rows)")

    # 3. Orders Dataset (Includes orphan FKs, bad quantities, bad dates, duplicate order IDs)
    orders_data = [
        {"order_id": "5001", "customer_id": "101", "product_id": "201", "quantity": "1", "unit_price": "1299.99", "order_date": "2024-01-10"},
        {"order_id": "5002", "customer_id": "102", "product_id": "202", "quantity": "2", "unit_price": "29.99", "order_date": "2024-01-12"},
        {"order_id": "5003", "customer_id": "103", "product_id": "203", "quantity": "1", "unit_price": "89.50", "order_date": "15/01/2024"},  # Slash date
        {"order_id": "5004", "customer_id": "9999", "product_id": "201", "quantity": "1", "unit_price": "1299.99", "order_date": "2024-01-20"},  # Orphan customer FK
        {"order_id": "5005", "customer_id": "105", "product_id": "8888", "quantity": "3", "unit_price": "10.00", "order_date": "2024-02-01"},  # Orphan product FK
        {"order_id": "5006", "customer_id": "101", "product_id": "202", "quantity": "-5", "unit_price": "29.99", "order_date": "2024-02-05"},  # Negative quantity
        {"order_id": "5001", "customer_id": "101", "product_id": "201", "quantity": "1", "unit_price": "1299.99", "order_date": "2024-01-10"},  # Duplicate order
        {"order_id": "5007", "customer_id": "107", "product_id": "205", "quantity": "2", "unit_price": "249.00", "order_date": "2024-02-14"},
        {"order_id": "5008", "customer_id": "102", "product_id": "207", "quantity": "1", "unit_price": "450.00", "order_date": "2024-03-01"},
    ]
    df_orders = pd.DataFrame(orders_data)
    orders_file = target_dir / "orders.csv"
    df_orders.to_csv(orders_file, index=False)
    logger.info(f"Generated raw orders file: {orders_file} ({len(df_orders)} rows)")

    logger.info("=== SAMPLE DATA GENERATION COMPLETED ===")


if __name__ == "__main__":
    generate_sample_csvs()
