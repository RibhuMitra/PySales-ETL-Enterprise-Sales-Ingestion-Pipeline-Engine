"""
Unit Tests for Extract Module
"""

import pytest
import pandas as pd
from etl_pipeline.extract.extractor import CSVExtractor


def test_extract_single_file_success(tmp_raw_dir):
    extractor = CSVExtractor(raw_data_dir=tmp_raw_dir)
    df = extractor.extract_file("customers.csv", required_columns=["customer_id", "email"])
    assert isinstance(df, pd.DataFrame)
    assert not df.empty
    assert "customer_id" in df.columns
    assert len(df) == 4  # Includes raw duplicates


def test_extract_file_missing(tmp_raw_dir):
    extractor = CSVExtractor(raw_data_dir=tmp_raw_dir)
    with pytest.raises(FileNotFoundError):
        extractor.extract_file("non_existent_file.csv")


def test_extract_missing_header(tmp_raw_dir):
    extractor = CSVExtractor(raw_data_dir=tmp_raw_dir)
    with pytest.raises(ValueError, match="missing expected headers"):
        extractor.extract_file("customers.csv", required_columns=["non_existent_header"])


def test_extract_all_datasets(tmp_raw_dir):
    extractor = CSVExtractor(raw_data_dir=tmp_raw_dir)
    datasets = extractor.extract_all()
    assert "customers" in datasets
    assert "products" in datasets
    assert "orders" in datasets
