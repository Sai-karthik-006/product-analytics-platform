"""
Database Connection Module
============================

Provides SQLAlchemy-based PostgreSQL connectivity for the Streamlit dashboard.
Uses connection pooling and graceful error handling.
Loads credentials from .env file via python-dotenv.

Author: Product Analytics Team
Version: 1.1.0
"""

import os
import sys
import traceback
from pathlib import Path

import streamlit as st
import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

# Load .env from the streamlit_app directory
from dotenv import load_dotenv

_env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(_env_path)


# =============================================================================
# DATABASE CONFIGURATION
# =============================================================================

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "product_analytics")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "postgres")

DATABASE_URL = f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"


# =============================================================================
# CONNECTION MANAGEMENT
# =============================================================================

@st.cache_resource
def get_engine() -> Engine:
    """
    Create and cache a SQLAlchemy engine with connection pooling.

    Returns:
        SQLAlchemy Engine instance.
    """
    engine = create_engine(
        DATABASE_URL,
        pool_size=5,
        max_overflow=10,
        pool_pre_ping=True,
        pool_recycle=3600,
    )
    return engine


def test_connection() -> tuple[bool, Exception | None]:
    """
    Test if the database connection is alive by executing SELECT 1.

    Returns:
        Tuple of (success: bool, exception: Exception | None).
    """
    try:
        engine = get_engine()
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True, None
    except Exception as e:
        # Print full traceback to terminal for debugging
        print(f"[DATABASE ERROR] Connection failed: {e}", file=sys.stderr)
        traceback.print_exc(file=sys.stderr)
        return False, e


# =============================================================================
# QUERY EXECUTION
# =============================================================================

def run_query(query: str, params: dict | None = None) -> pd.DataFrame:
    """
    Execute a SQL query and return results as a DataFrame.

    Args:
        query: SQL query string.
        params: Optional dictionary of query parameters.

    Returns:
        DataFrame with query results, or empty DataFrame on error.
    """
    try:
        engine = get_engine()
        with engine.connect() as conn:
            df = pd.read_sql(text(query), conn, params=params)
        return df
    except SQLAlchemyError as e:
        print(f"[DATABASE ERROR] Query failed: {e}", file=sys.stderr)
        st.error(f"Database query error: {e}")
        st.exception(e)
        return pd.DataFrame()
    except Exception as e:
        print(f"[UNEXPECTED ERROR] {e}", file=sys.stderr)
        st.error(f"Unexpected error: {e}")
        st.exception(e)
        return pd.DataFrame()


# =============================================================================
# EXECUTIVE DASHBOARD QUERIES
# =============================================================================

@st.cache_data(ttl=300)
def get_total_revenue() -> float:
    """Get total revenue from paid orders."""
    df = run_query(
        "SELECT COALESCE(SUM(total_amount), 0) AS revenue FROM orders WHERE payment_status = 'Paid'"
    )
    return float(df["revenue"].iloc[0]) if not df.empty else 0.0


@st.cache_data(ttl=300)
def get_total_orders() -> int:
    """Get total number of orders."""
    df = run_query("SELECT COUNT(*) AS cnt FROM orders")
    return int(df["cnt"].iloc[0]) if not df.empty else 0


@st.cache_data(ttl=300)
def get_total_users() -> int:
    """Get total number of registered users."""
    df = run_query("SELECT COUNT(*) AS cnt FROM users")
    return int(df["cnt"].iloc[0]) if not df.empty else 0


@st.cache_data(ttl=300)
def get_total_products() -> int:
    """Get total number of products in catalog."""
    df = run_query("SELECT COUNT(*) AS cnt FROM products")
    return int(df["cnt"].iloc[0]) if not df.empty else 0


@st.cache_data(ttl=300)
def get_revenue_trend() -> pd.DataFrame:
    """Get monthly revenue trend for paid orders."""
    return run_query("""
        SELECT
            DATE_TRUNC('month', order_date)::date AS month,
            SUM(total_amount) AS revenue,
            COUNT(order_id) AS orders
        FROM orders
        WHERE payment_status = 'Paid'
        GROUP BY DATE_TRUNC('month', order_date)
        ORDER BY month
    """)


@st.cache_data(ttl=300)
def get_top_products(limit: int = 10) -> pd.DataFrame:
    """Get top products by revenue."""
    return run_query(f"""
        SELECT
            p.product_name,
            p.category,
            SUM(oi.quantity * oi.unit_price) AS revenue,
            SUM(oi.quantity) AS units_sold
        FROM order_items oi
        JOIN products p ON oi.product_id = p.product_id
        JOIN orders o ON oi.order_id = o.order_id
        WHERE o.payment_status = 'Paid'
        GROUP BY p.product_name, p.category
        ORDER BY revenue DESC
        LIMIT {limit}
    """)


@st.cache_data(ttl=300)
def get_revenue_by_category() -> pd.DataFrame:
    """Get revenue breakdown by product category."""
    return run_query("""
        SELECT
            p.category,
            SUM(oi.quantity * oi.unit_price) AS revenue,
            SUM(oi.quantity) AS units_sold,
            COUNT(DISTINCT o.order_id) AS order_count
        FROM order_items oi
        JOIN products p ON oi.product_id = p.product_id
        JOIN orders o ON oi.order_id = o.order_id
        WHERE o.payment_status = 'Paid'
        GROUP BY p.category
        ORDER BY revenue DESC
    """)


@st.cache_data(ttl=300)
def get_payment_method_distribution() -> pd.DataFrame:
    """Get order count and revenue by payment method."""
    return run_query("""
        SELECT
            payment_method,
            COUNT(*) AS order_count,
            SUM(total_amount) AS revenue
        FROM orders
        WHERE payment_status = 'Paid'
        GROUP BY payment_method
        ORDER BY revenue DESC
    """)


# =============================================================================
# CUSTOMER ANALYTICS QUERIES
# =============================================================================

@st.cache_data(ttl=300)
def get_dau() -> pd.DataFrame:
    """Get Daily Active Users over time."""
    return run_query("""
        SELECT
            DATE(event_time) AS activity_date,
            COUNT(DISTINCT user_id) AS dau
        FROM events
        GROUP BY DATE(event_time)
        ORDER BY activity_date
    """)


@st.cache_data(ttl=300)
def get_mau() -> pd.DataFrame:
    """Get Monthly Active Users over time."""
    return run_query("""
        SELECT
            DATE_TRUNC('month', event_time)::date AS month,
            COUNT(DISTINCT user_id) AS mau
        FROM events
        GROUP BY DATE_TRUNC('month', event_time)
        ORDER BY month
    """)


@st.cache_data(ttl=300)
def get_new_vs_returning() -> pd.DataFrame:
    """Get new vs returning users per month."""
    return run_query("""
        WITH first_activity AS (
            SELECT user_id, MIN(DATE(event_time)) AS first_active_date
            FROM events GROUP BY user_id
        )
        SELECT
            DATE_TRUNC('month', e.event_time)::date AS month,
            COUNT(DISTINCT CASE
                WHEN DATE_TRUNC('month', fa.first_active_date) = DATE_TRUNC('month', e.event_time)
                THEN e.user_id END) AS new_users,
            COUNT(DISTINCT CASE
                WHEN DATE_TRUNC('month', fa.first_active_date) < DATE_TRUNC('month', e.event_time)
                THEN e.user_id END) AS returning_users
        FROM events e
        JOIN first_activity fa ON e.user_id = fa.user_id
        GROUP BY DATE_TRUNC('month', e.event_time)
        ORDER BY month
    """)


@st.cache_data(ttl=300)
def get_session_duration_distribution() -> pd.DataFrame:
    """Get session duration buckets."""
    return run_query("""
        WITH buckets AS (
            SELECT
                CASE
                    WHEN EXTRACT(EPOCH FROM (logout_time - login_time)) / 60 < 5 THEN '0-5 min'
                    WHEN EXTRACT(EPOCH FROM (logout_time - login_time)) / 60 < 15 THEN '5-15 min'
                    WHEN EXTRACT(EPOCH FROM (logout_time - login_time)) / 60 < 30 THEN '15-30 min'
                    WHEN EXTRACT(EPOCH FROM (logout_time - login_time)) / 60 < 60 THEN '30-60 min'
                    ELSE '60+ min'
                END AS duration_bucket,
                CASE
                    WHEN EXTRACT(EPOCH FROM (logout_time - login_time)) / 60 < 5 THEN 1
                    WHEN EXTRACT(EPOCH FROM (logout_time - login_time)) / 60 < 15 THEN 2
                    WHEN EXTRACT(EPOCH FROM (logout_time - login_time)) / 60 < 30 THEN 3
                    WHEN EXTRACT(EPOCH FROM (logout_time - login_time)) / 60 < 60 THEN 4
                    ELSE 5
                END AS sort_order
            FROM sessions
        )
        SELECT duration_bucket, COUNT(*) AS session_count, sort_order
        FROM buckets
        GROUP BY duration_bucket, sort_order
        ORDER BY sort_order
    """)


@st.cache_data(ttl=300)
def get_top_customer_locations() -> pd.DataFrame:
    """Get user counts and revenue by city."""
    return run_query("""
        SELECT
            u.city,
            COUNT(DISTINCT u.user_id) AS total_users,
            COUNT(DISTINCT o.order_id) AS total_orders,
            COALESCE(SUM(o.total_amount), 0) AS revenue
        FROM users u
        LEFT JOIN orders o ON u.user_id = o.user_id AND o.payment_status = 'Paid'
        GROUP BY u.city
        ORDER BY revenue DESC
    """)


# =============================================================================
# PRODUCT ANALYTICS QUERIES
# =============================================================================

@st.cache_data(ttl=300)
def get_best_selling_products(limit: int = 15) -> pd.DataFrame:
    """Get best-selling products by units sold."""
    return run_query(f"""
        SELECT
            p.product_name,
            p.category,
            p.price,
            SUM(oi.quantity) AS units_sold,
            SUM(oi.quantity * oi.unit_price) AS revenue
        FROM order_items oi
        JOIN products p ON oi.product_id = p.product_id
        JOIN orders o ON oi.order_id = o.order_id
        WHERE o.payment_status = 'Paid'
        GROUP BY p.product_name, p.category, p.price
        ORDER BY units_sold DESC
        LIMIT {limit}
    """)


@st.cache_data(ttl=300)
def get_category_performance() -> pd.DataFrame:
    """Get detailed category performance metrics."""
    return run_query("""
        SELECT
            p.category,
            COUNT(DISTINCT p.product_id) AS products_in_category,
            SUM(oi.quantity) AS total_units_sold,
            SUM(oi.quantity * oi.unit_price) AS total_revenue,
            ROUND(AVG(oi.unit_price), 2) AS avg_price,
            COUNT(DISTINCT o.order_id) AS order_count
        FROM products p
        LEFT JOIN order_items oi ON p.product_id = oi.product_id
        LEFT JOIN orders o ON oi.order_id = o.order_id AND o.payment_status = 'Paid'
        GROUP BY p.category
        ORDER BY total_revenue DESC NULLS LAST
    """)


@st.cache_data(ttl=300)
def get_inventory_summary() -> pd.DataFrame:
    """Get inventory health summary per category."""
    return run_query("""
        WITH sales AS (
            SELECT oi.product_id, SUM(oi.quantity) AS total_sold
            FROM order_items oi
            JOIN orders o ON oi.order_id = o.order_id
            WHERE o.payment_status = 'Paid'
            GROUP BY oi.product_id
        )
        SELECT
            p.category,
            SUM(p.stock) AS total_stock,
            COALESCE(SUM(s.total_sold), 0) AS total_sold,
            COUNT(p.product_id) AS product_count,
            ROUND(AVG(p.stock)::numeric, 0) AS avg_stock_per_product
        FROM products p
        LEFT JOIN sales s ON p.product_id = s.product_id
        GROUP BY p.category
        ORDER BY total_stock DESC
    """)


# =============================================================================
# SALES ANALYTICS QUERIES
# =============================================================================

@st.cache_data(ttl=300)
def get_monthly_revenue() -> pd.DataFrame:
    """Get monthly revenue with growth calculation."""
    return run_query("""
        WITH monthly AS (
            SELECT
                DATE_TRUNC('month', order_date)::date AS month,
                SUM(total_amount) AS revenue,
                COUNT(*) AS orders
            FROM orders
            WHERE payment_status = 'Paid'
            GROUP BY DATE_TRUNC('month', order_date)
        )
        SELECT
            month,
            revenue,
            orders,
            LAG(revenue) OVER (ORDER BY month) AS prev_revenue,
            ROUND(
                (revenue - LAG(revenue) OVER (ORDER BY month)) * 100.0
                / NULLIF(LAG(revenue) OVER (ORDER BY month), 0), 2
            ) AS growth_pct
        FROM monthly
        ORDER BY month
    """)


@st.cache_data(ttl=300)
def get_average_order_value() -> pd.DataFrame:
    """Get average order value trend by month."""
    return run_query("""
        SELECT
            DATE_TRUNC('month', order_date)::date AS month,
            ROUND(AVG(total_amount), 2) AS aov,
            COUNT(*) AS orders
        FROM orders
        WHERE payment_status = 'Paid'
        GROUP BY DATE_TRUNC('month', order_date)
        ORDER BY month
    """)


@st.cache_data(ttl=300)
def get_conversion_rate() -> pd.DataFrame:
    """Get monthly conversion rate (login to purchase)."""
    return run_query("""
        WITH visitors AS (
            SELECT DATE_TRUNC('month', event_time)::date AS month, COUNT(DISTINCT user_id) AS logins
            FROM events WHERE event_name = 'Login'
            GROUP BY DATE_TRUNC('month', event_time)
        ),
        buyers AS (
            SELECT DATE_TRUNC('month', event_time)::date AS month, COUNT(DISTINCT user_id) AS purchasers
            FROM events WHERE event_name = 'Purchase'
            GROUP BY DATE_TRUNC('month', event_time)
        )
        SELECT
            v.month,
            v.logins,
            COALESCE(b.purchasers, 0) AS purchasers,
            ROUND(COALESCE(b.purchasers, 0) * 100.0 / NULLIF(v.logins, 0), 2) AS conversion_rate
        FROM visitors v
        LEFT JOIN buyers b ON v.month = b.month
        ORDER BY v.month
    """)


@st.cache_data(ttl=300)
def get_sales_by_payment_method() -> pd.DataFrame:
    """Get monthly sales breakdown by payment method."""
    return run_query("""
        SELECT
            DATE_TRUNC('month', order_date)::date AS month,
            payment_method,
            COUNT(*) AS orders,
            SUM(total_amount) AS revenue
        FROM orders
        WHERE payment_status = 'Paid'
        GROUP BY DATE_TRUNC('month', order_date), payment_method
        ORDER BY month, revenue DESC
    """)
