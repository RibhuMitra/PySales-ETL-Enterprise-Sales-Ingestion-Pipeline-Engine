"""
Extract Module
==============
Data Engineering Concept: What is ETL & The Extraction Phase
------------------------------------------------------------
1. What is ETL?
   ETL stands for Extract, Transform, Load — the standard data pipeline architectural pattern:
   - Extract: Collect raw data from source systems (CSV, JSON, SQL databases, REST APIs).
   - Transform: Clean, format, deduplicate, validate, and compute business metrics.
   - Load: Insert cleaned data into target data store (PostgreSQL, Data Warehouse, Data Lake).

2. Why Extraction is Important:
   Raw source systems are untrusted. Data can be corrupt, missing, or malformed.
   The Extract stage isolates source IO operations from data transformation logic.
   It reads files safely, validates schema headers, and converts raw files into in-memory
   DataFrames for downstream processing.

3. How Pandas Reads CSV Files:
   `pd.read_csv()` opens a text file, parses delimiters (commas), handles quotation marks,
   and constructs a tabular Pandas DataFrame stored efficiently in memory.
"""

from pathlib import Path
from typing import Dict, List, Optional
import pandas as pd

from etl_pipeline.config.settings import settings
from etl_pipeline.utils.logger import logger


class CSVExtractor:
    """
    Handles extracting raw data from CSV files into Pandas DataFrames.
    Includes validation for file presence, non-empty content, and column header presence.
    """

    def __init__(self, raw_data_dir: Optional[Path] = None):
        """
        Initialize extractor with target raw data directory.

        Args:
            raw_data_dir: Path to directory containing raw CSV files.
        """
        self.raw_data_dir = raw_data_dir or settings.raw_data_path

    def extract_file(self, filename: str, required_columns: Optional[List[str]] = None) -> pd.DataFrame:
        """
        Reads a single CSV file safely into a Pandas DataFrame.

        Args:
            filename: Target CSV filename (e.g. 'customers.csv').
            required_columns: Optional list of expected column header names.

        Returns:
            pd.DataFrame: Extracted raw data DataFrame.

        Raises:
            FileNotFoundError: If the file does not exist.
            ValueError: If file is empty or missing required schema columns.
        """
        file_path = self.raw_data_dir / filename
        logger.info(f"[EXTRACT] Attempting to read CSV file: '{file_path}'")

        # 1. Check File Existence
        if not file_path.is_file():
            error_msg = f"[EXTRACT ERROR] Source CSV file missing: '{file_path}'"
            logger.error(error_msg)
            raise FileNotFoundError(error_msg)

        # 2. Read CSV into Pandas DataFrame
        try:
            df = pd.read_csv(file_path, dtype=str)  # Read all as strings initially for clean parsing
        except pd.errors.EmptyDataError:
            error_msg = f"[EXTRACT ERROR] CSV file is completely empty: '{file_path}'"
            logger.error(error_msg)
            raise ValueError(error_msg)
        except Exception as e:
            error_msg = f"[EXTRACT ERROR] Failed to parse CSV file '{file_path}': {e}"
            logger.error(error_msg)
            raise ValueError(error_msg)

        # 3. Check Row Count
        if df.empty:
            logger.warning(f"[EXTRACT WARNING] CSV file '{filename}' contains 0 data rows.")

        # 4. Schema Header Validation
        if required_columns:
            missing_cols = [col for col in required_columns if col not in df.columns]
            if missing_cols:
                error_msg = f"[EXTRACT ERROR] File '{filename}' is missing expected headers: {missing_cols}"
                logger.error(error_msg)
                raise ValueError(error_msg)

        logger.info(f"[EXTRACT SUCCESS] Extracted {len(df)} rows and {len(df.columns)} columns from '{filename}'.")
        return df

    def extract_all(self) -> Dict[str, pd.DataFrame]:
        """
        Convenience method to extract all standard project raw CSV datasets.

        Returns:
            Dict[str, pd.DataFrame]: Dictionary mapping table name -> extracted DataFrame.
        """
        logger.info("=== STARTING EXTRACT STAGE ===")
        datasets = {}

        # 1. Extract Customers
        datasets["customers"] = self.extract_file(
            "customers.csv",
            required_columns=["customer_id", "name", "email", "join_date", "city"]
        )

        # 2. Extract Products
        datasets["products"] = self.extract_file(
            "products.csv",
            required_columns=["product_id", "product_name", "category", "unit_price"]
        )

        # 3. Extract Orders
        datasets["orders"] = self.extract_file(
            "orders.csv",
            required_columns=["order_id", "customer_id", "product_id", "quantity", "unit_price", "order_date"]
        )

        logger.info(f"=== EXTRACT STAGE COMPLETED. Extracted {len(datasets)} datasets. ===")
        return datasets
