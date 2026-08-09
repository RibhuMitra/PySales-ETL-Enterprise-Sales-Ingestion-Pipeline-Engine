"""
Transform Module
================
Data Engineering Concept: The Transformation Phase & Data Cleansing
------------------------------------------------------------------
Raw data is rarely clean. Garbage in, garbage out!
The Transform phase enforces data quality, business rules, and relational integrity.

Transformation Operations Explained:
1. Deduplication:
   Duplicate records can skew analytics (e.g. double-counting revenue).
   We remove duplicate primary keys keeping the first valid record.

2. Handling Missing Values:
   Missing keys (e.g. customer_id=NaN) break relational database constraints.
   We impute missing non-critical text fields (e.g. city -> 'Unknown') and drop records missing required primary keys.

3. Type Conversions:
   CSV data is parsed as strings. We cast columns to native Python/Pandas types:
   - Integers: `customer_id`, `product_id`, `quantity`
   - Numeric Floats: `unit_price`, `total_price`
   - Datetime / Date: `join_date`, `order_date`

4. Text Normalization:
   Inconsistent text strings like ' john@EMAIL.com ' vs 'john@email.com' cause grouping errors.
   We trim whitespace, lowercase emails, and title-case names.

5. Derived / Calculated Columns:
   - `total_price`: Product of `quantity` and `unit_price`.
   - `order_month`: `YYYY-MM` string format derived from `order_date` for monthly aggregation.

6. Referential Integrity & Outlier Removal:
   We remove orders with negative/zero prices or quantities, and drop orphan orders
   that reference non-existent customers or products.
"""

from typing import Dict, Tuple
import pandas as pd
import numpy as np

from etl_pipeline.utils.logger import logger


class DataTransformer:
    """
    Transforms and cleans raw DataFrames extracted from CSV files.
    """

    def clean_customers(self, df_raw: pd.DataFrame) -> pd.DataFrame:
        """
        Cleans raw Customer DataFrame.

        Steps:
        1. Remove exact & primary key duplicates (`customer_id`).
        2. Trim whitespace & normalize text formatting (name -> Title Case, email -> lower).
        3. Impute missing city values with 'Unknown'.
        4. Cast `customer_id` to integer and `join_date` to date.
        5. Drop records with invalid or missing primary keys/dates.

        Args:
            df_raw: Extracted raw customers DataFrame.

        Returns:
            pd.DataFrame: Cleaned customers DataFrame.
        """
        logger.info("[TRANSFORM] Cleaning Customers data...")
        df = df_raw.copy()
        initial_count = len(df)

        # 1. Clean Column Names (snake_case, stripped)
        df.columns = [col.strip().lower().replace(" ", "_") for col in df.columns]

        # 2. Text Normalization & Whitespace Trimming
        for col in ["name", "email", "city"]:
            if col in df.columns:
                df[col] = df[col].astype(str).str.strip()

        df["email"] = df["email"].str.lower()
        df["name"] = df["name"].str.title()
        df["city"] = df["city"].replace({"nan": "Unknown", "None": "Unknown", "": "Unknown"}).fillna("Unknown")
        df["city"] = df["city"].str.title()

        # 3. Handle Missing Primary Key / ID Conversion
        df["customer_id"] = pd.to_numeric(df["customer_id"], errors="coerce")
        df = df.dropna(subset=["customer_id"])
        df["customer_id"] = df["customer_id"].astype(int)

        # 4. Date Type Conversion
        df["join_date"] = pd.to_datetime(df["join_date"], errors="coerce").dt.date
        df = df.dropna(subset=["join_date"])

        # 5. Deduplication by Primary Key (Keep First)
        df = df.drop_duplicates(subset=["customer_id"], keep="first")
        df = df.drop_duplicates(subset=["email"], keep="first")

        # 6. Add Audit Timestamp Column
        df["created_at"] = pd.Timestamp.utcnow()

        final_count = len(df)
        logger.info(f"[TRANSFORM SUCCESS] Customers: {initial_count} raw rows -> {final_count} clean rows ({initial_count - final_count} invalid/duplicate dropped).")
        return df

    def clean_products(self, df_raw: pd.DataFrame) -> pd.DataFrame:
        """
        Cleans raw Product DataFrame.

        Steps:
        1. Normalize column names & trim string whitespace.
        2. Cast `product_id` to int and `unit_price` to float.
        3. Filter out negative or zero unit prices.
        4. Impute missing categories with 'General'.
        5. Deduplicate by `product_id`.

        Args:
            df_raw: Extracted raw products DataFrame.

        Returns:
            pd.DataFrame: Cleaned products DataFrame.
        """
        logger.info("[TRANSFORM] Cleaning Products data...")
        df = df_raw.copy()
        initial_count = len(df)

        # 1. Clean Column Names
        df.columns = [col.strip().lower().replace(" ", "_") for col in df.columns]

        # 2. Text Normalization
        for col in ["product_name", "category"]:
            if col in df.columns:
                df[col] = df[col].astype(str).str.strip().str.title()

        df["category"] = df["category"].replace({"nan": "General", "None": "General", "": "General"}).fillna("General")

        # 3. Numeric Conversions
        df["product_id"] = pd.to_numeric(df["product_id"], errors="coerce")
        df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce")

        # Drop invalid missing IDs or prices
        df = df.dropna(subset=["product_id", "unit_price"])
        df["product_id"] = df["product_id"].astype(int)
        df["unit_price"] = df["unit_price"].astype(float)

        # 4. Remove Invalid Records (Prices <= 0)
        df = df[df["unit_price"] > 0]

        # 5. Deduplicate by Primary Key
        df = df.drop_duplicates(subset=["product_id"], keep="first")

        # 6. Add Audit Timestamp Column
        df["created_at"] = pd.Timestamp.utcnow()

        final_count = len(df)
        logger.info(f"[TRANSFORM SUCCESS] Products: {initial_count} raw rows -> {final_count} clean rows ({initial_count - final_count} dropped).")
        return df

    def clean_orders(
        self,
        df_raw: pd.DataFrame,
        valid_customer_ids: pd.Series,
        valid_product_ids: pd.Series
    ) -> pd.DataFrame:
        """
        Cleans raw Orders DataFrame and calculates derived features.

        Steps:
        1. Normalize column names & trim string whitespace.
        2. Convert IDs & quantities to integer, unit prices to float.
        3. Drop rows with invalid numeric conversions or negative values.
        4. Enforce Referential Integrity: Keep only orders referencing existing customer & product IDs.
        5. Calculate derived metric `total_price = quantity * unit_price`.
        6. Calculate derived date column `order_month` (`YYYY-MM`).
        7. Deduplicate by `order_id`.

        Args:
            df_raw: Extracted raw orders DataFrame.
            valid_customer_ids: Series of clean valid customer_id values.
            valid_product_ids: Series of clean valid product_id values.

        Returns:
            pd.DataFrame: Cleaned & enriched orders DataFrame.
        """
        logger.info("[TRANSFORM] Cleaning Orders data...")
        df = df_raw.copy()
        initial_count = len(df)

        # 1. Clean Column Names
        df.columns = [col.strip().lower().replace(" ", "_") for col in df.columns]

        # 2. Convert Data Types
        for col in ["order_id", "customer_id", "product_id", "quantity"]:
            df[col] = pd.to_numeric(df[col], errors="coerce")

        df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce")

        # Drop rows with NaN in essential numeric columns
        df = df.dropna(subset=["order_id", "customer_id", "product_id", "quantity", "unit_price"])

        # Cast integer IDs & quantity
        df["order_id"] = df["order_id"].astype(int)
        df["customer_id"] = df["customer_id"].astype(int)
        df["product_id"] = df["product_id"].astype(int)
        df["quantity"] = df["quantity"].astype(int)
        df["unit_price"] = df["unit_price"].astype(float)

        # 3. Filter Out Invalid/Negative Values
        df = df[(df["quantity"] > 0) & (df["unit_price"] > 0)]

        # 4. Date Type Conversion & Parsing
        df["order_date_dt"] = pd.to_datetime(df["order_date"], errors="coerce")
        df = df.dropna(subset=["order_date_dt"])
        df["order_date"] = df["order_date_dt"].dt.date

        # 5. Create Derived Feature Columns
        # Total Price = quantity * unit_price (rounded to 2 decimal places)
        df["total_price"] = (df["quantity"] * df["unit_price"]).round(2)
        # Order Month = YYYY-MM
        df["order_month"] = df["order_date_dt"].dt.strftime("%Y-%m")
        df["status"] = "COMPLETED"
        df["created_at"] = pd.Timestamp.utcnow()

        # Drop temporary datetime column
        df = df.drop(columns=["order_date_dt"])

        # 6. Enforce Referential Integrity (Foreign Key Validation)
        # Keep only orders where customer_id exists in clean customers table
        # AND product_id exists in clean products table
        valid_cust_set = set(valid_customer_ids)
        valid_prod_set = set(valid_product_ids)

        fk_filter = df["customer_id"].isin(valid_cust_set) & df["product_id"].isin(valid_prod_set)
        orphan_count = len(df[~fk_filter])
        if orphan_count > 0:
            logger.warning(f"[TRANSFORM WARNING] Dropping {orphan_count} orphan orders referencing invalid customer or product IDs.")

        df = df[fk_filter]

        # 7. Deduplicate by Primary Key
        df = df.drop_duplicates(subset=["order_id"], keep="first")

        final_count = len(df)
        logger.info(f"[TRANSFORM SUCCESS] Orders: {initial_count} raw rows -> {final_count} clean rows ({initial_count - final_count} dropped).")
        return df

    def transform_all(self, raw_datasets: Dict[str, pd.DataFrame]) -> Dict[str, pd.DataFrame]:
        """
        Orchestrates full transformation lifecycle across all extracted raw datasets.

        Args:
            raw_datasets: Dictionary of extracted raw DataFrames.

        Returns:
            Dict[str, pd.DataFrame]: Dictionary of cleaned & enriched DataFrames.
        """
        logger.info("=== STARTING TRANSFORM STAGE ===")
        cleaned_datasets = {}

        # 1. Clean Customers
        cleaned_customers = self.clean_customers(raw_datasets["customers"])
        cleaned_datasets["customers"] = cleaned_customers

        # 2. Clean Products
        cleaned_products = self.clean_products(raw_datasets["products"])
        cleaned_datasets["products"] = cleaned_products

        # 3. Clean Orders (using clean customer & product primary keys for FK validation)
        cleaned_orders = self.clean_orders(
            df_raw=raw_datasets["orders"],
            valid_customer_ids=cleaned_customers["customer_id"],
            valid_product_ids=cleaned_products["product_id"]
        )
        cleaned_datasets["orders"] = cleaned_orders

        logger.info("=== TRANSFORM STAGE COMPLETED SUCCESSFULLY. ===")
        return cleaned_datasets
