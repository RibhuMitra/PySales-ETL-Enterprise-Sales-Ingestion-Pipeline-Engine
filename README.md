# PySales-ETL: Enterprise Sales Ingestion & Pipeline Engine

[![Python 3.13+](https://img.shields.io/badge/python-3.13+-blue.svg)](https://www.python.org/)
[![PostgreSQL](https://img.shields.io/badge/database-postgresql-blue.svg)](https://www.postgresql.org/)
[![Pandas](https://img.shields.io/badge/library-pandas-red.svg)](https://pandas.pydata.org/)
[![SQLAlchemy](https://img.shields.io/badge/orm-sqlalchemy-red.svg)](https://www.sqlalchemy.org/)
[![Pytest](https://img.shields.io/badge/testing-pytest-green.svg)](https://docs.pytest.org/)
[![Docker](https://img.shields.io/badge/container-docker-blue.svg)](https://www.docker.com/)

**PySales-ETL** is a high-performance, modular **Extract, Transform, Load (ETL)** engine designed for automated sales data ingestion, cleansing, feature engineering, and relational storage. Built with Python 3.13, Pandas, SQLAlchemy, PostgreSQL, and Docker, the pipeline ingests dirty daily transaction feeds, enforces strict schema validation and foreign key constraints, and idempotently populates relational PostgreSQL data stores.

---

## 🏗️ Architecture Overview

The system follows a decoupling-by-stage architecture separating data extraction, cleansing/transformation, and database loading:

```
+-------------------+         +------------------------+         +-----------------------+
|   RAW DATA FEEDS  | ------> |  TRANSFORM & ENRICH    | ------> |  POSTGRESQL WAREHOUSE |
| Customers / Orders| Extract | Pandas Cleansing Engine| Load    | Indexed SQL Tables    |
+-------------------+         +------------------------+         +-----------------------+
```

---

## ⚡ Key Pipeline Capabilities

- **Idempotent Ingestion**: Pre-checks existing database primary keys before issuing chunked inserts, guaranteeing safe re-runability without duplicate record errors.
- **Strict Data Validation & Cleaning**: Automates text normalization, missing value imputation, type casting, date standardizations, and outlier filtering.
- **Derived Metric Engineering**: Automatically calculates transaction totals (`quantity * unit_price`), time partition strings (`order_month = YYYY-MM`), and audit creation timestamps.
- **Referential Integrity Enforcement**: Automatically drops orphan transaction records that reference non-existent customer or product primary keys.
- **Type-Safe Configuration**: Powered by Pydantic `BaseSettings` for environment-driven, 12-Factor app configuration.
- **Comprehensive Observability**: Dual console and persistent file logging (`logs/etl.log`) capturing execution timelines, throughput metrics, and row count audits.

---

## 📂 Repository Structure

```
.
├── etl_pipeline/
│   ├── config/
│   │   └── settings.py       # Environment configuration & validation (Pydantic)
│   ├── database/
│   │   ├── connection.py     # Connection pooling & session transaction management
│   │   └── models.py         # SQLAlchemy ORM declarative schema models
│   ├── extract/
│   │   └── extractor.py      # Schema-validated CSV data ingestion engine
│   ├── transform/
│   │   └── transformer.py    # Data cleansing, normalization & feature engineering
│   ├── load/
│   │   └── loader.py         # Idempotent bulk loading into PostgreSQL
│   └── utils/
│       └── logger.py         # Formatted dual-target logging utility
├── data/
│   ├── raw/                  # Raw incoming CSV feeds
│   └── processed/            # Staged clean datasets
├── logs/                     # Application audit logs (etl.log)
├── tests/                    # Pytest unit & integration test suite
├── .env.example              # Environment variables template
├── Dockerfile                # Multi-stage Python application container
├── docker-compose.yml        # PostgreSQL & ETL app container orchestrator
├── generate_sample_data.py   # Synthetic raw feed generator
├── main.py                   # Main pipeline CLI orchestrator
├── requirements.txt          # Pinned project dependencies
└── README.md                 # Project documentation
```

---

## 🗄️ Database Schema Model

```mermaid
erDiagram
    CUSTOMERS ||--o{ ORDERS : places
    PRODUCTS ||--o{ ORDERS : contains

    CUSTOMERS {
        int customer_id PK
        string name
        string email UK
        date join_date
        string city
        datetime created_at
    }

    PRODUCTS {
        int product_id PK
        string product_name
        string category
        numeric unit_price
        datetime created_at
    }

    ORDERS {
        int order_id PK
        int customer_id FK
        int product_id FK
        int quantity
        numeric unit_price
        numeric total_price
        date order_date
        string order_month
        string status
        datetime created_at
    }
```

---

## ⚙️ Processing Stages

### 1. Ingestion (`etl_pipeline/extract/extractor.py`)
- Ingests raw CSV feeds with strict header checking.
- Validates file presence, encoding, and non-empty guarantees.

### 2. Transformation (`etl_pipeline/transform/transformer.py`)
- **Deduplication**: Eliminates primary key collisions and identical records.
- **Normalization**: Trims whitespace, lowercases email strings, and title-cases name strings.
- **Feature Engineering**: Calculates line item totals and monthly partition keys (`YYYY-MM`).
- **Integrity Filter**: Drops orphan transactions failing foreign key lookups against customer/product catalogs.

### 3. Loading (`etl_pipeline/load/loader.py`)
- Auto-provisions target relational schemas (`Base.metadata.create_all()`).
- Filters out already-inserted records for complete pipeline idempotency.
- Executes chunked multi-row SQL insertions (`to_sql(chunksize=1000, method='multi')`).

---

## 🚀 Execution & Deployment

### Quickstart with Docker Compose

Spin up PostgreSQL and execute the ETL application inside isolated containers:

```bash
docker compose up --build
```

### Local Execution

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Generate Sample Data Feeds**:
   ```bash
   python generate_sample_data.py
   ```

3. **Execute ETL Pipeline**:
   ```bash
   python main.py
   ```

---

## 🧪 Automated Testing Suite

The project includes unit and integration tests powered by `pytest` using in-memory SQLite fixtures to test database operations cleanly without external infrastructure dependencies:

```bash
pytest tests/ -v
```

Expected Output:
```
tests/test_extract.py ....                                              [ 40%]
tests/test_load.py ..                                                   [ 60%]
tests/test_transform.py ...                                             [ 90%]
tests/test_validation.py .                                              [100%]

============================== 10 passed in 0.28s ==============================
```
