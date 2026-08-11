"""
End-to-End Data Pipeline Integrity & Schema Validation Tests
"""

import pandas as pd
from etl_pipeline.extract.extractor import CSVExtractor
from etl_pipeline.transform.transformer import DataTransformer
from etl_pipeline.load.loader import PostgresLoader


def test_full_pipeline_flow(tmp_raw_dir, in_memory_db_engine):
    # 1. Extract
    extractor = CSVExtractor(raw_data_dir=tmp_raw_dir)
    raw_data = extractor.extract_all()

    # 2. Transform
    transformer = DataTransformer()
    clean_data = transformer.transform_all(raw_data)

    # Assert clean row counts after dropping duplicate & invalid rows
    assert len(clean_data["customers"]) == 2  # 4 raw -> 2 clean
    assert len(clean_data["products"]) == 2   # 3 raw -> 2 clean (dropped negative price)
    assert len(clean_data["orders"]) == 2     # 3 raw -> 2 clean (dropped orphan customer 9999)

    # 3. Load
    loader = PostgresLoader(engine=in_memory_db_engine)
    metrics = loader.load_all(clean_data)

    assert metrics["customers"] == 2
    assert metrics["products"] == 2
    assert metrics["orders"] == 2
