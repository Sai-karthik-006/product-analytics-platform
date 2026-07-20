"""
Utility Module for Product Analytics Dashboard
================================================

Provides shared utility functions used across all data generator modules.
Includes logging setup, CSV export, progress tracking, and helper functions.

Author: Product Analytics Team
Version: 1.0.0
"""

import logging
import time
from pathlib import Path
from typing import Any
from functools import wraps

import pandas as pd
import numpy as np

from config import (
    DATASETS_DIR,
    CSV_ENCODING,
    CSV_INDEX,
    CSV_SEPARATOR,
    LOG_FORMAT,
    LOG_DATE_FORMAT,
    LOG_LEVEL,
)


def setup_logger(name: str) -> logging.Logger:
    """
    Create and configure a logger instance.

    Args:
        name: Name of the logger (typically __name__ of calling module).

    Returns:
        Configured logging.Logger instance.
    """
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, LOG_LEVEL))

    # Avoid adding duplicate handlers
    if not logger.handlers:
        console_handler = logging.StreamHandler()
        console_handler.setLevel(getattr(logging, LOG_LEVEL))
        formatter = logging.Formatter(LOG_FORMAT, datefmt=LOG_DATE_FORMAT)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

    return logger


def export_to_csv(df: pd.DataFrame, filename: str, output_dir: Path = DATASETS_DIR) -> Path:
    """
    Export a DataFrame to CSV with standardized settings.

    Args:
        df: DataFrame to export.
        filename: Name of the output CSV file.
        output_dir: Directory to save the file in.

    Returns:
        Path to the exported CSV file.

    Raises:
        IOError: If the file cannot be written.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    filepath = output_dir / filename

    df.to_csv(
        filepath,
        index=CSV_INDEX,
        encoding=CSV_ENCODING,
        sep=CSV_SEPARATOR,
    )

    return filepath


def timer_decorator(func):
    """
    Decorator to measure and log execution time of a function.

    Args:
        func: Function to wrap.

    Returns:
        Wrapped function with timing.
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        logger = setup_logger(func.__module__)
        start_time = time.time()
        logger.info(f"Starting: {func.__name__}()")

        result = func(*args, **kwargs)

        elapsed = time.time() - start_time
        logger.info(f"Completed: {func.__name__}() in {elapsed:.2f}s")

        return result

    return wrapper


def generate_unique_ids(prefix: str, count: int) -> list[str]:
    """
    Generate a list of unique IDs with a given prefix.

    Args:
        prefix: String prefix for IDs (e.g., 'USR', 'PRD').
        count: Number of IDs to generate.

    Returns:
        List of formatted unique ID strings.

    Example:
        >>> generate_unique_ids('USR', 3)
        ['USR00001', 'USR00002', 'USR00003']
    """
    width = len(str(count)) + 1
    return [f"{prefix}{str(i).zfill(width)}" for i in range(1, count + 1)]


def weighted_random_choice(
    rng: np.random.Generator,
    options: list[Any],
    weights: list[float],
    size: int = 1,
) -> np.ndarray:
    """
    Make weighted random selections from a list of options.

    Args:
        rng: NumPy random generator instance.
        options: List of items to choose from.
        weights: Probability weights for each option.
        size: Number of selections to make.

    Returns:
        NumPy array of selected items.
    """
    probabilities = np.array(weights) / np.sum(weights)
    return rng.choice(options, size=size, p=probabilities)


def random_dates_between(
    rng: np.random.Generator,
    start: pd.Timestamp,
    end: pd.Timestamp,
    size: int = 1,
) -> pd.DatetimeIndex:
    """
    Generate random datetime values between two timestamps.

    Args:
        rng: NumPy random generator instance.
        start: Start of the date range (inclusive).
        end: End of the date range (inclusive).
        size: Number of dates to generate.

    Returns:
        DatetimeIndex of random datetimes.
    """
    start_ts = start.value // 10**9
    end_ts = end.value // 10**9
    random_ts = rng.integers(start_ts, end_ts, size=size)
    return pd.to_datetime(random_ts, unit="s")


def validate_dataframe(df: pd.DataFrame, expected_columns: list[str], name: str) -> bool:
    """
    Validate a DataFrame has expected columns and no fully null columns.

    Args:
        df: DataFrame to validate.
        expected_columns: List of expected column names.
        name: Name of the dataset for logging.

    Returns:
        True if valid, raises ValueError otherwise.
    """
    logger = setup_logger(__name__)

    missing_cols = set(expected_columns) - set(df.columns)
    if missing_cols:
        raise ValueError(f"[{name}] Missing columns: {missing_cols}")

    fully_null = [col for col in df.columns if df[col].isnull().all()]
    if fully_null:
        raise ValueError(f"[{name}] Fully null columns: {fully_null}")

    logger.info(f"[{name}] Validation passed: {len(df):,} rows, {len(df.columns)} columns")
    return True


def print_dataframe_summary(df: pd.DataFrame, name: str) -> None:
    """
    Print a summary of a generated DataFrame for monitoring.

    Args:
        df: DataFrame to summarize.
        name: Name of the dataset.
    """
    logger = setup_logger(__name__)
    logger.info(f"{'=' * 60}")
    logger.info(f"Dataset: {name}")
    logger.info(f"Rows: {len(df):,} | Columns: {len(df.columns)}")
    logger.info(f"Memory Usage: {df.memory_usage(deep=True).sum() / 1024 / 1024:.2f} MB")
    logger.info(f"Null Values: {df.isnull().sum().sum()}")
    logger.info(f"{'=' * 60}")
