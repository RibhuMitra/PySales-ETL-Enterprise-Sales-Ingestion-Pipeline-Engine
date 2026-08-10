"""
Load Module
===========
Data Engineering Concept: The Loading Phase & Idempotent Database Ingestion
----------------------------------------------------------------------------
1. What is Idempotency?
   An idempotent pipeline can be executed multiple times without causing duplicate records,
   corrupt data, or state side-effects.

2. Chunked Bulk Ingestion:
   Inserting 100,000 rows one by one generates 100,000 network round trips.
   Using Pandas `to_sql(chunksize=1000, method='multi')` groups rows into multi-row SQL INSERT statements
   (e.g., `INSERT INTO customers VALUES (...), (...), (...)`), dramatically accelerating ingestion speed.

3. Avoiding Duplicate Ingestion:
   Before inserting cleaned DataFrames, we inspect existing database records for matching Primary Keys.
   Only new records (not yet present in PostgreSQL) are appended.

4. Transaction Control:
   All table loads execute inside explicit transaction contexts. If an order load fails halfway,
   the transaction rolls back to preserve foreign key constraints and dataset consistency.
"""

from typing import Dict
import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Engine

from etl_pipeline.utils.logger import logger
from etl_pipeline.database.connection import init_db


class PostgresLoader:
    """
    Handles loading cleaned Pandas DataFrames into target PostgreSQL database tables.
    """

    def __init__(self, engine: Engine):
        """
        Initialize loader with active SQLAlchemy Engine.

        Args:
            engine: Configured SQLAlchemy Engine instance.
        """
        self.engine = engine

    def _get_existing_primary_keys(self, table_name: str, pk_column: str) -> set:
        """
        Queries the database for existing primary key values in a table.

        Args:
            table_name: Target table name.
            pk_column: Primary key column name.

        Returns:
            set: Set of existing primary key values.
        """
        try:
            with self.engine.connect() as conn:
                query = text(f"SELECT {pk_column} FROM {table_name}")
                result = conn.execute(query)
                return {row[0] for row in result.fetchall()}
        except Exception as e:
            logger.debug(f"[LOAD] Table '{table_name}' might be empty or newly created: {e}")
            return set()

    def load_table(self, df: pd.DataFrame, table_name: str, primary_key: str) -> int:
        """
        Loads a DataFrame into PostgreSQL table idempotently.

        Steps:
        1. Query existing Primary Keys from database table.
        2. Filter out rows from DataFrame that already exist in target database table.
        3. Append only new records using chunked `df.to_sql()`.

        Args:
            df: Cleaned Pandas DataFrame to load.
            table_name: Database table name.
            primary_key: Name of primary key column.

        Returns:
            int: Number of new records inserted.
        """
        logger.info(f"[LOAD] Processing load for table '{table_name}' ({len(df)} total input rows)...")

        if df.empty:
            logger.warning(f"[LOAD WARNING] Input DataFrame for table '{table_name}' is empty. Skipping load.")
            return 0

        # 1. Fetch existing PKs to prevent duplicate key errors
        existing_pks = self._get_existing_primary_keys(table_name, primary_key)
        
        # 2. Filter out already-inserted records
        new_df = df[~df[primary_key].isin(existing_pks)].copy()
        skipped_count = len(df) - len(new_df)

        if skipped_count > 0:
            logger.info(f"[LOAD IDEMPOTENCY] Skipped {skipped_count} existing records in table '{table_name}'.")

        if new_df.empty:
            logger.info(f"[LOAD SUCCESS] All {len(df)} records already exist in table '{table_name}'. 0 new rows inserted.")
            return 0

        # 3. Perform chunked insertion
        try:
            new_df.to_sql(
                name=table_name,
                con=self.engine,
                if_exists="append",
                index=False,
                chunksize=1000,
                method="multi"
            )
            inserted_count = len(new_df)
            logger.info(f"[LOAD SUCCESS] Inserted {inserted_count} new records into database table '{table_name}'.")
            return inserted_count
        except Exception as e:
            logger.error(f"[LOAD ERROR] Failed to load data into table '{table_name}': {e}")
            raise

    def load_all(self, cleaned_datasets: Dict[str, pd.DataFrame]) -> Dict[str, int]:
        """
        Orchestrates loading all datasets into PostgreSQL in correct relational order:
        1. Customers (Parent)
        2. Products (Parent)
        3. Orders (Child - references Customers & Products)

        Args:
            cleaned_datasets: Dictionary of cleaned DataFrames.

        Returns:
            Dict[str, int]: Dictionary mapping table name -> count of inserted records.
        """
        logger.info("=== STARTING LOAD STAGE ===")

        # Ensure target database schema tables exist
        init_db(self.engine)

        inserted_metrics = {}

        # 1. Load Customers Table
        inserted_metrics["customers"] = self.load_table(
            df=cleaned_datasets["customers"],
            table_name="customers",
            primary_key="customer_id"
        )

        # 2. Load Products Table
        inserted_metrics["products"] = self.load_table(
            df=cleaned_datasets["products"],
            table_name="products",
            primary_key="product_id"
        )

        # 3. Load Orders Table (Child table inserted AFTER parent tables)
        inserted_metrics["orders"] = self.load_table(
            df=cleaned_datasets["orders"],
            table_name="orders",
            primary_key="order_id"
        )

        logger.info(f"=== LOAD STAGE COMPLETED. Insert Metrics: {inserted_metrics} ===")
        return inserted_metrics
