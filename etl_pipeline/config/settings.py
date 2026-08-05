"""
Configuration Module
====================
Data Engineering Concept: Environment Configuration & 12-Factor App Principles
-----------------------------------------------------------------------------
In production data engineering pipelines, NEVER hardcode database credentials,
file paths, or secrets directly in your code. Hardcoding leads to security vulnerabilities
and makes moving between environments (Local -> Staging -> Production) difficult.

We use `pydantic-settings` alongside `.env` files to:
1. Validate configuration parameters at startup (e.g., ensure ports are valid integers).
2. Cast environment variables into strongly typed Python objects automatically.
3. Provide sensible fallbacks for local development.
"""

from pathlib import Path
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application Settings schema validated via Pydantic.
    Automatically reads environment variables matching field names (case-insensitive)
    or loads them from a .env file.
    """

    # Database Configuration
    db_host: str = Field(default="localhost", description="PostgreSQL host address")
    db_port: int = Field(default=5432, description="PostgreSQL port")
    db_user: str = Field(default="etl_user", description="PostgreSQL user name")
    db_password: str = Field(default="etl_password", description="PostgreSQL password")
    db_name: str = Field(default="sales_etl_db", description="PostgreSQL database name")

    # Directory Paths
    base_dir: Path = Field(default_factory=lambda: Path(__file__).resolve().parent.parent.parent)
    data_raw_dir: Path = Field(default=Path("data/raw"), description="Directory holding raw extracted CSV files")
    data_processed_dir: Path = Field(default=Path("data/processed"), description="Directory holding clean staging CSV files")
    log_dir: Path = Field(default=Path("logs"), description="Directory storing execution log files")
    log_level: str = Field(default="INFO", description="Logging verbosity level (DEBUG, INFO, WARNING, ERROR)")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    @property
    def database_url(self) -> str:
        """
        Constructs a standard SQLAlchemy connection URI string for PostgreSQL.
        Format: postgresql+psycopg2://user:password@host:port/dbname
        """
        return f"postgresql+psycopg2://{self.db_user}:{self.db_password}@{self.db_host}:{self.db_port}/{self.db_name}"

    @property
    def raw_data_path(self) -> Path:
        """Absolute path to the raw data directory."""
        if self.data_raw_dir.is_absolute():
            return self.data_raw_dir
        return self.base_dir / self.data_raw_dir

    @property
    def processed_data_path(self) -> Path:
        """Absolute path to the processed data directory."""
        if self.data_processed_dir.is_absolute():
            return self.data_processed_dir
        return self.base_dir / self.data_processed_dir

    @property
    def log_file_path(self) -> Path:
        """Absolute path to the primary log file."""
        log_directory = self.log_dir if self.log_dir.is_absolute() else self.base_dir / self.log_dir
        log_directory.mkdir(parents=True, exist_ok=True)
        return log_directory / "etl.log"


# Instantiated global settings object for access across modules
settings = Settings()
