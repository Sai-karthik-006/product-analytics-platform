"""
Main Orchestrator for Product Analytics Dashboard
====================================================

Executes the complete data generation pipeline sequentially:
1. Generate Users (10,000)
2. Generate Products (500)
3. Generate Sessions (80,000)
4. Generate Orders (40,000) + Order Items (120,000)
5. Generate Events (300,000)
6. Validate All Datasets

Author: Product Analytics Team
Version: 1.0.0
"""

import sys
import time
import logging
from pathlib import Path

# Add project root to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import DATASETS_DIR, NUM_USERS, NUM_PRODUCTS, NUM_SESSIONS, NUM_ORDERS, NUM_EVENTS
from utils import setup_logger

from generate_users import generate_users
from generate_products import generate_products
from generate_sessions import generate_sessions
from generate_orders import generate_orders
from generate_events import generate_events
from data_validator import validate_datasets

logger = setup_logger(__name__)


def print_banner() -> None:
    """Print the application startup banner."""
    banner = """
╔══════════════════════════════════════════════════════════════════════╗
║             PRODUCT ANALYTICS DASHBOARD - DATA PIPELINE             ║
║                                                                      ║
║  Generating production-grade synthetic analytics data                ║
║  for e-commerce product analytics and Power BI dashboards            ║
╚══════════════════════════════════════════════════════════════════════╝
    """
    print(banner)


def print_pipeline_config() -> None:
    """Print the pipeline configuration summary."""
    logger.info("Pipeline Configuration:")
    logger.info(f"  Users:       {NUM_USERS:>10,}")
    logger.info(f"  Products:    {NUM_PRODUCTS:>10,}")
    logger.info(f"  Sessions:    {NUM_SESSIONS:>10,}")
    logger.info(f"  Orders:      {NUM_ORDERS:>10,}")
    logger.info(f"  Events:      {NUM_EVENTS:>10,}")
    logger.info(f"  Output Dir:  {DATASETS_DIR}")
    logger.info("-" * 60)


def run_pipeline() -> None:
    """
    Execute the complete data generation pipeline.

    Runs each generator in sequence, passing DataFrames between stages
    to maintain referential integrity. Validates all outputs at the end.

    Raises:
        SystemExit: If critical validation errors are found.
    """
    pipeline_start = time.time()

    print_banner()
    print_pipeline_config()

    try:
        # =====================================================================
        # STEP 1: Generate Users
        # =====================================================================
        logger.info("=" * 60)
        logger.info("STEP 1/6: Generating Users Dataset")
        logger.info("=" * 60)
        users_df = generate_users()
        logger.info(f"✓ Users generated: {len(users_df):,} records\n")

        # =====================================================================
        # STEP 2: Generate Products
        # =====================================================================
        logger.info("=" * 60)
        logger.info("STEP 2/6: Generating Products Dataset")
        logger.info("=" * 60)
        products_df = generate_products()
        logger.info(f"✓ Products generated: {len(products_df):,} records\n")

        # =====================================================================
        # STEP 3: Generate Sessions
        # =====================================================================
        logger.info("=" * 60)
        logger.info("STEP 3/6: Generating Sessions Dataset")
        logger.info("=" * 60)
        sessions_df = generate_sessions(users_df=users_df)
        logger.info(f"✓ Sessions generated: {len(sessions_df):,} records\n")

        # =====================================================================
        # STEP 4: Generate Orders + Order Items
        # =====================================================================
        logger.info("=" * 60)
        logger.info("STEP 4/6: Generating Orders & Order Items Datasets")
        logger.info("=" * 60)
        orders_df, order_items_df = generate_orders(
            users_df=users_df,
            products_df=products_df,
        )
        logger.info(f"✓ Orders generated: {len(orders_df):,} records")
        logger.info(f"✓ Order items generated: {len(order_items_df):,} records\n")

        # =====================================================================
        # STEP 5: Generate Events
        # =====================================================================
        logger.info("=" * 60)
        logger.info("STEP 5/6: Generating Events Dataset")
        logger.info("=" * 60)
        events_df = generate_events(users_df=users_df, sessions_df=sessions_df)
        logger.info(f"✓ Events generated: {len(events_df):,} records\n")

        # =====================================================================
        # STEP 6: Validate All Datasets
        # =====================================================================
        logger.info("=" * 60)
        logger.info("STEP 6/6: Running Data Validation")
        logger.info("=" * 60)
        report = validate_datasets()

        # =====================================================================
        # PIPELINE SUMMARY
        # =====================================================================
        pipeline_elapsed = time.time() - pipeline_start

        logger.info("\n" + "=" * 60)
        logger.info("PIPELINE COMPLETE")
        logger.info("=" * 60)
        logger.info(f"Total execution time: {pipeline_elapsed:.2f} seconds")
        logger.info(f"Total records generated: {len(users_df) + len(products_df) + len(sessions_df) + len(orders_df) + len(order_items_df) + len(events_df):,}")
        logger.info(f"Output directory: {DATASETS_DIR}")
        logger.info(f"Validation: {report.passed_checks}/{report.total_checks} checks passed")

        if report.error_count > 0:
            logger.error(f"⚠ {report.error_count} validation error(s) found!")
            sys.exit(1)
        else:
            logger.info("✓ All validations passed successfully!")

    except KeyboardInterrupt:
        logger.warning("\nPipeline interrupted by user.")
        sys.exit(130)
    except Exception as e:
        logger.exception(f"Pipeline failed with error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    run_pipeline()
