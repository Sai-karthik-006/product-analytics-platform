"""
PostgreSQL Data Import Module
================================

Connects to PostgreSQL, reads all generated CSV files from the datasets folder,
and inserts them into the existing tables in correct dependency order using
transactional safety with rollback on failure.

Usage:
    py python/import_to_postgres.py
    py python/import_to_postgres.py --host localhost --port 5432 --dbname product_analytics

Author: Product Analytics Team
Version: 1.0.0
"""

import sys
import time
import argparse
import io
from pathlib import Path
from dataclasses import dataclass

import pandas as pd
import psycopg2
from psycopg2 import sql, extras

# =============================================================================
# CONFIGURATION
# =============================================================================

# Project paths
PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent
DATASETS_DIR: Path = PROJECT_ROOT / "datasets"


@dataclass
class DBConfig:
    """PostgreSQL connection configuration."""
    host: str = "localhost"
    port: int = 5432
    dbname: str = "product_analytics"
    user: str = "postgres"
    password: str = "postgres"


# Table import order (respects foreign key dependencies)
# Parents must be imported before children.
IMPORT_ORDER: list[dict] = [
    {
        "table": "users",
        "csv_file": "users.csv",
        "columns": [
            "user_id", "full_name", "email", "gender",
            "city", "signup_date", "acquisition_channel",
        ],
    },
    {
        "table": "products",
        "csv_file": "products.csv",
        "columns": [
            "product_id", "product_name", "category", "price", "stock",
        ],
    },
    {
        "table": "sessions",
        "csv_file": "sessions.csv",
        "columns": [
            "session_id", "user_id", "login_time",
            "logout_time", "device", "browser",
        ],
    },
    {
        "table": "orders",
        "csv_file": "orders.csv",
        "columns": [
            "order_id", "user_id", "order_date",
            "payment_method", "payment_status", "total_amount",
        ],
    },
    {
        "table": "order_items",
        "csv_file": "order_items.csv",
        "columns": [
            "item_id", "order_id", "product_id", "quantity", "unit_price",
        ],
    },
    {
        "table": "events",
        "csv_file": "events.csv",
        "columns": [
            "event_id", "user_id", "session_id", "event_name", "event_time",
        ],
    },
]


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def print_header() -> None:
    """Print the import script banner."""
    print("\n" + "=" * 70)
    print("  PRODUCT ANALYTICS DASHBOARD - PostgreSQL Data Import")
    print("=" * 70)


def print_progress(table: str, rows: int, elapsed: float) -> None:
    """Print progress for a completed table import."""
    print(f"  ✓ {table:<15} | {rows:>10,} rows | {elapsed:.2f}s")


def get_connection(config: DBConfig) -> psycopg2.extensions.connection:
    """
    Establish a PostgreSQL connection.

    Args:
        config: Database connection parameters.

    Returns:
        Active psycopg2 connection.

    Raises:
        psycopg2.OperationalError: If connection fails.
    """
    print(f"\n  Connecting to PostgreSQL...")
    print(f"    Host:     {config.host}:{config.port}")
    print(f"    Database: {config.dbname}")
    print(f"    User:     {config.user}")

    conn = psycopg2.connect(
        host=config.host,
        port=config.port,
        dbname=config.dbname,
        user=config.user,
        password=config.password,
    )
    print(f"  ✓ Connected successfully.\n")
    return conn


def truncate_tables(conn: psycopg2.extensions.connection) -> None:
    """
    Truncate all tables in reverse dependency order before import.

    Uses CASCADE to handle foreign key relationships.

    Args:
        conn: Active database connection.
    """
    print("  Truncating existing data...")
    with conn.cursor() as cur:
        for table_info in reversed(IMPORT_ORDER):
            table = table_info["table"]
            cur.execute(
                sql.SQL("TRUNCATE TABLE {} CASCADE").format(sql.Identifier(table))
            )
    conn.commit()
    print("  ✓ All tables truncated.\n")


def import_table_copy(
    conn: psycopg2.extensions.connection,
    table: str,
    csv_file: str,
    columns: list[str],
) -> int:
    """
    Import a CSV file into a PostgreSQL table using COPY (fastest method).

    Uses StringIO buffer with copy_expert for high-throughput bulk loading.
    This is significantly faster than row-by-row INSERT.

    Args:
        conn: Active database connection.
        table: Target table name.
        csv_file: CSV filename in the datasets directory.
        columns: Ordered list of column names.

    Returns:
        Number of rows imported.

    Raises:
        FileNotFoundError: If CSV file doesn't exist.
        psycopg2.Error: If database insert fails.
    """
    filepath = DATASETS_DIR / csv_file

    if not filepath.exists():
        raise FileNotFoundError(f"CSV file not found: {filepath}")

    # Read CSV with pandas for data type handling
    df = pd.read_csv(filepath)

    # Reorder columns to match table schema
    df = df[columns]

    # Use COPY FROM with StringIO buffer for maximum performance
    buffer = io.StringIO()
    df.to_csv(buffer, index=False, header=False, sep="\t", na_rep="\\N")
    buffer.seek(0)

    with conn.cursor() as cur:
        # Build COPY command
        col_identifiers = sql.SQL(", ").join(
            sql.Identifier(col) for col in columns
        )
        copy_sql = sql.SQL(
            "COPY {} ({}) FROM STDIN WITH (FORMAT text, DELIMITER E'\\t', NULL '\\N')"
        ).format(sql.Identifier(table), col_identifiers)

        cur.copy_expert(copy_sql.as_string(conn), buffer)

    return len(df)


def verify_row_counts(conn: psycopg2.extensions.connection) -> dict[str, int]:
    """
    Query row counts for all imported tables and verify against expectations.

    Args:
        conn: Active database connection.

    Returns:
        Dictionary of table names to row counts.
    """
    expected_counts = {
        "users": 10_000,
        "products": 500,
        "sessions": 80_000,
        "orders": 40_000,
        "order_items": 120_000,
        "events": 300_000,
    }

    print("\n" + "-" * 70)
    print("  VERIFICATION: Row Counts")
    print("-" * 70)
    print(f"  {'Table':<15} | {'Actual':>10} | {'Expected':>10} | {'Status'}")
    print(f"  {'-'*15}-+-{'-'*10}-+-{'-'*10}-+-{'-'*10}")

    actual_counts = {}
    all_ok = True

    with conn.cursor() as cur:
        for table_info in IMPORT_ORDER:
            table = table_info["table"]
            cur.execute(
                sql.SQL("SELECT COUNT(*) FROM {}").format(sql.Identifier(table))
            )
            count = cur.fetchone()[0]
            actual_counts[table] = count
            expected = expected_counts.get(table, 0)

            # Allow 5% tolerance for items/events due to distribution algorithms
            tolerance = 0.05
            lower = int(expected * (1 - tolerance))
            upper = int(expected * (1 + tolerance))
            status = "✓ OK" if lower <= count <= upper else "✗ MISMATCH"

            if not (lower <= count <= upper):
                all_ok = False

            print(f"  {table:<15} | {count:>10,} | {expected:>10,} | {status}")

    print(f"  {'-'*15}-+-{'-'*10}-+-{'-'*10}-+-{'-'*10}")
    total = sum(actual_counts.values())
    print(f"  {'TOTAL':<15} | {total:>10,} |")
    print()

    if all_ok:
        print("  ✓ All row counts verified successfully!")
    else:
        print("  ⚠ Some tables have unexpected row counts.")

    return actual_counts


# =============================================================================
# MAIN IMPORT FUNCTION
# =============================================================================

def run_import(config: DBConfig) -> None:
    """
    Execute the full data import pipeline.

    1. Connect to PostgreSQL
    2. Truncate existing data
    3. Import each CSV in dependency order (inside a transaction)
    4. Commit on success or rollback on any failure
    5. Verify final row counts

    Args:
        config: Database connection parameters.
    """
    print_header()

    conn = None
    committed = False
    try:
        conn = get_connection(config)

        # Truncate before import (committed separately)
        truncate_tables(conn)

        # Import all tables within a single transaction
        print("  Importing CSV data into PostgreSQL...")
        print(f"  Source: {DATASETS_DIR}")
        print(f"  {'Table':<15} | {'Rows':>10} | {'Time'}")
        print(f"  {'-'*15}-+-{'-'*10}-+-{'-'*10}")

        total_start = time.time()
        total_rows = 0

        for table_info in IMPORT_ORDER:
            table = table_info["table"]
            csv_file = table_info["csv_file"]
            columns = table_info["columns"]

            start = time.time()
            rows = import_table_copy(conn, table, csv_file, columns)
            elapsed = time.time() - start

            total_rows += rows
            print_progress(table, rows, elapsed)

        # Commit the transaction — data is now durable
        conn.commit()
        committed = True

        total_elapsed = time.time() - total_start
        print(f"  {'-'*15}-+-{'-'*10}-+-{'-'*10}")
        print(f"  {'TOTAL':<15} | {total_rows:>10,} | {total_elapsed:.2f}s")
        print(f"\n  ✓ All data committed successfully.")

        # Verify row counts (read-only queries)
        verify_row_counts(conn)

        # End the implicit transaction from verify SELECTs before
        # switching to autocommit mode for ANALYZE.
        conn.commit()

        # Run ANALYZE for query optimizer (requires autocommit mode)
        print("\n  Running ANALYZE for query optimizer statistics...")
        conn.autocommit = True
        with conn.cursor() as cur:
            for table_info in IMPORT_ORDER:
                cur.execute(
                    sql.SQL("ANALYZE {}").format(sql.Identifier(table_info["table"]))
                )
        print("  ✓ ANALYZE complete.")

    except FileNotFoundError as e:
        print(f"\n  ✗ ERROR: {e}")
        print("    Run 'python main.py' first to generate datasets.")
        if conn and not committed:
            conn.rollback()
        sys.exit(1)

    except psycopg2.OperationalError as e:
        print(f"\n  ✗ CONNECTION ERROR: {e}")
        print("    Ensure PostgreSQL is running and credentials are correct.")
        print("    Create the database with: createdb product_analytics")
        print("    Create schema with: psql -d product_analytics -f database/schema.sql")
        if conn and not committed:
            conn.rollback()
        sys.exit(1)

    except psycopg2.Error as e:
        print(f"\n  ✗ DATABASE ERROR: {e}")
        if conn and not committed:
            print("    Rolling back transaction...")
            conn.rollback()
            print("  ✓ Rollback complete. No partial data was committed.")
        else:
            print("    Data was already committed. ANALYZE may have failed but data is safe.")
        sys.exit(1)

    except Exception as e:
        print(f"\n  ✗ UNEXPECTED ERROR: {e}")
        if conn and not committed:
            conn.rollback()
        sys.exit(1)

    finally:
        if conn:
            conn.close()
            print("\n  Connection closed.")

    print("\n" + "=" * 70)
    print("  IMPORT COMPLETE")
    print("=" * 70 + "\n")


# =============================================================================
# CLI ENTRY POINT
# =============================================================================

def parse_args() -> DBConfig:
    """
    Parse command-line arguments for database connection.

    Returns:
        DBConfig with values from CLI or defaults.
    """
    parser = argparse.ArgumentParser(
        description="Import Product Analytics CSV data into PostgreSQL",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  py python/import_to_postgres.py
  py python/import_to_postgres.py --host localhost --port 5432
  py python/import_to_postgres.py --dbname product_analytics --user admin --password secret
        """,
    )
    parser.add_argument("--host", default="localhost", help="PostgreSQL host (default: localhost)")
    parser.add_argument("--port", type=int, default=5432, help="PostgreSQL port (default: 5432)")
    parser.add_argument("--dbname", default="product_analytics", help="Database name (default: product_analytics)")
    parser.add_argument("--user", default="postgres", help="Database user (default: postgres)")
    parser.add_argument("--password", default="postgres", help="Database password (default: postgres)")

    args = parser.parse_args()

    return DBConfig(
        host=args.host,
        port=args.port,
        dbname=args.dbname,
        user=args.user,
        password=args.password,
    )


if __name__ == "__main__":
    config = parse_args()
    run_import(config)
