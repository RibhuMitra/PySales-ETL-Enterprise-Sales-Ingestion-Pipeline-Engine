"""
Main ETL Pipeline Orchestrator Entrypoint
==========================================
Data Engineering Concept: Pipeline Orchestration & End-to-End Execution
-----------------------------------------------------------------------
This script ties together all individual ETL pipeline components:
1. Setup & Config: Load settings, establish logging, check raw data presence.
2. Connection Verification: Confirm target database accessibility.
3. EXTRACT: Ingest raw CSV datasets into Pandas DataFrames.
4. TRANSFORM: Clean dirty data, impute missing values, compute derived features.
5. LOAD: Idempotently insert clean records into PostgreSQL database tables.
6. Monitoring: Log execution metrics, row counts, runtime duration, and audit statistics.
"""

import sys
import time
from pathlib import Path

from etl_pipeline.config.settings import settings
from etl_pipeline.utils.logger import logger
from etl_pipeline.database.connection import get_db_engine, verify_db_connection, init_db
from etl_pipeline.extract.extractor import CSVExtractor
from etl_pipeline.transform.transformer import DataTransformer
from etl_pipeline.load.loader import PostgresLoader
from generate_sample_data import generate_sample_csvs


def run_pipeline(db_url: str = None) -> bool:
    """
    Executes the full ETL Pipeline lifecycle.

    Args:
        db_url: Optional override database connection URL (e.g. SQLite for offline dev/tests).

    Returns:
        bool: True if pipeline completed successfully.
    """
    start_time = time.time()
    logger.info("==================================================")
    logger.info("       STARTING ETL PIPELINE EXECUTION            ")
    logger.info("==================================================")

    # Step 0: Ensure sample data files exist
    raw_dir = settings.raw_data_path
    required_files = ["customers.csv", "products.csv", "orders.csv"]
    missing_files = [f for f in required_files if not (raw_dir / f).exists()]

    if missing_files:
        logger.info(f"Missing raw CSV files {missing_files}. Triggering sample data generator...")
        generate_sample_csvs(raw_dir)

    try:
        # Step 1: Database Connection & Initialization
        engine = get_db_engine(custom_url=db_url)
        
        # Test connection unless using SQLite in-memory
        if "sqlite" not in engine.driver:
            verify_db_connection(engine)
        
        init_db(engine)

        # Step 2: EXTRACT Phase
        extractor = CSVExtractor(raw_data_dir=raw_dir)
        raw_datasets = extractor.extract_all()

        # Step 3: TRANSFORM Phase
        transformer = DataTransformer()
        clean_datasets = transformer.transform_all(raw_datasets)

        # Step 4: LOAD Phase
        loader = PostgresLoader(engine=engine)
        load_metrics = loader.load_all(clean_datasets)

        elapsed_time = time.time() - start_time
        logger.info("==================================================")
        logger.info("    ETL PIPELINE COMPLETED SUCCESSFULLY!          ")
        logger.info(f"    Total Runtime: {elapsed_time:.2f} seconds      ")
        logger.info(f"    Summary Rows Loaded into Database: {load_metrics}")
        logger.info("==================================================")
        return True

    except FileNotFoundError as fnf_err:
        logger.error(f"[PIPELINE CRITICAL ERROR] Data file missing: {fnf_err}")
        sys.exit(1)
    except ConnectionError as conn_err:
        logger.error(f"[PIPELINE CRITICAL ERROR] Database connectivity failure: {conn_err}")
        sys.exit(1)
    except Exception as exc:
        logger.exception(f"[PIPELINE CRITICAL ERROR] Unexpected failure during ETL run: {exc}")
        sys.exit(1)


if __name__ == "__main__":
    run_pipeline()
