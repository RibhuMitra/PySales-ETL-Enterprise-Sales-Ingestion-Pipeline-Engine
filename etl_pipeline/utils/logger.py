"""
Logging Module
==============
Data Engineering Concept: Observability & Logging
--------------------------------------------------
In automated data pipelines running on background servers, `print()` statements
are insufficient because:
1. Print output vanishes when the session ends or container restarts.
2. Prints lack timestamps, execution context, severity levels (INFO vs ERROR), and stack trace details.
3. Production pipelines need structured audit logs to track row counts, execution duration, and failures.

This module configures a centralized logger that outputs formatted log messages
simultaneously to:
- Standard Console (stdout): For real-time monitoring during runs.
- Log File (`logs/etl.log`): For persistent auditing and troubleshooting.
"""

import logging
import sys
from pathlib import Path
from etl_pipeline.config.settings import settings


def setup_logger(name: str = "ETL_Pipeline") -> logging.Logger:
    """
    Initializes and returns a configured logger instance.

    Args:
        name: Name of the logger module.

    Returns:
        logging.Logger: Fully configured Logger object.
    """
    logger = logging.getLogger(name)

    # Convert string log level (e.g., 'INFO') to logging level constant
    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)
    logger.setLevel(log_level)

    # Avoid duplicate log handlers if function is called multiple times
    if logger.handlers:
        return logger

    # Log message format specification: Timestamp | Log Level | Logger Name | Message
    log_format = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # 1. Console Handler (stdout)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    console_handler.setFormatter(log_format)
    logger.addHandler(console_handler)

    # 2. File Handler (etl.log)
    try:
        log_file = settings.log_file_path
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setLevel(log_level)
        file_handler.setFormatter(log_format)
        logger.addHandler(file_handler)
    except Exception as e:
        console_handler.emit(
            logging.LogRecord(
                name=name,
                level=logging.WARNING,
                pathname=__file__,
                lineno=60,
                msg=f"Could not create file log handler: {e}. Falling back to console only.",
                args=(),
                exc_info=None
            )
        )

    return logger


# Default application-wide logger
logger = setup_logger()
