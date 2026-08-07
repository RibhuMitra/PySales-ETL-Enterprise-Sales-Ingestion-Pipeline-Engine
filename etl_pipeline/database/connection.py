"""
Database Connection & Engine Module
====================================
Data Engineering Concept: Database Connections & Transaction Management
-----------------------------------------------------------------------
1. Connection Engine:
   The SQLAlchemy `Engine` acts as a factory and connection poolmanager for PostgreSQL connections.
   Instead of creating new TCP connections for every database query (which is slow),
   the engine reuses a pool of active connections.

2. Transactions (ACID):
   Database operations must be Atomic, Consistent, Isolated, and Durable (ACID).
   When loading multiple DataFrames into a database, we wrap updates inside transactions:
   - If ALL inserts succeed -> COMMIT (changes saved permanently).
   - If ANY insert fails -> ROLLBACK (all changes discarded, avoiding partial corrupt states).

3. Schema Creation (`create_all`):
   Automatically creates database tables defined in `models.py` if they do not exist yet.
"""

import time
from contextlib import contextmanager
from typing import Generator
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker, Session

from etl_pipeline.config.settings import settings
from etl_pipeline.utils.logger import logger
from etl_pipeline.database.models import Base


def get_db_engine(custom_url: str = None) -> Engine:
    """
    Creates and returns a SQLAlchemy Engine for PostgreSQL database operations.

    Args:
        custom_url: Optional custom connection string (useful for testing SQLite/in-memory).

    Returns:
        Engine: SQLAlchemy Engine instance configured with connection pooling.
    """
    db_url = custom_url or settings.database_url
    engine = create_engine(
        db_url,
        pool_pre_ping=True,  # Test connection viability before issuing queries
        pool_size=5,         # Number of connections to keep open in pool
        max_overflow=10,     # Maximum additional temporary connections
        echo=False           # Set to True for debugging SQL output
    )
    return engine


def verify_db_connection(engine: Engine, retries: int = 5, delay: int = 2) -> bool:
    """
    Healthcheck function that tests connectivity to PostgreSQL database.
    Retries multiple times to allow Docker containers time to initialize.

    Args:
        engine: SQLAlchemy Engine object.
        retries: Maximum connection attempt count.
        delay: Seconds to wait between retry attempts.

    Returns:
        bool: True if connection succeeds.
    
    Raises:
        ConnectionError: If all retries fail.
    """
    logger.info(f"Testing database connection to host '{settings.db_host}'...")
    for attempt in range(1, retries + 1):
        try:
            with engine.connect() as conn:
                result = conn.execute(text("SELECT 1")).scalar()
                if result == 1:
                    logger.info("Database connection test SUCCESSFUL!")
                    return True
        except Exception as e:
            logger.warning(f"Database connection attempt {attempt}/{retries} failed: {e}")
            if attempt < retries:
                logger.info(f"Retrying connection in {delay} seconds...")
                time.sleep(delay)

    error_msg = f"Failed to connect to PostgreSQL database after {retries} attempts."
    logger.error(error_msg)
    raise ConnectionError(error_msg)


def init_db(engine: Engine) -> None:
    """
    Creates all database tables defined in SQLAlchemy models if they do not exist.

    Args:
        engine: SQLAlchemy Engine object.
    """
    logger.info("Initializing database schema and verifying tables...")
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables verified/created successfully.")
    except Exception as e:
        logger.error(f"Error initializing database schema: {e}")
        raise


@contextmanager
def get_db_session(engine: Engine) -> Generator[Session, None, None]:
    """
    Context manager providing a transactional SQLAlchemy Session.
    Automatically handles commit on success and rollback on failure.

    Yields:
        Session: Active database session.
    """
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception as e:
        session.rollback()
        logger.error(f"Transaction failed, rolling back session changes: {e}")
        raise
    finally:
        session.close()
