"""
Product Analytics Platform — Home
====================================
Run: py -m streamlit run streamlit_app/app.py
"""

import streamlit as st
from database import test_connection, get_total_revenue, get_total_orders, get_total_users, get_total_products

st.set_page_config(
    page_title="Product Analytics Platform",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.image("https://img.icons8.com/fluency/48/combo-chart.png", width=40)
    st.title("Product Analytics")
    st.caption("Enterprise Platform v3.0")
    st.divider()

    st.markdown("**Navigation**")
    st.page_link("app.py", label="🏠 Home", icon="🏠")
    st.page_link("pages/1_Executive_Dashboard.py", label="📈 Executive Dashboard")
    st.page_link("pages/2_Customer_Analytics.py", label="👥 Customer Analytics")
    st.page_link("pages/3_Product_Analytics.py", label="📦 Product Analytics")
    st.page_link("pages/4_Sales_Analytics.py", label="💰 Sales Analytics")
    st.page_link("pages/5_SQL_Insights.py", label="🔍 SQL Insights")

    st.divider()
    st.markdown("**Database**")
    connected, err = test_connection()
    if connected:
        st.success("🟢 Connected to PostgreSQL")
    else:
        st.error("🔴 Connection failed")
        st.exception(err)

    if st.button("🔄 Refresh Dashboard"):
        st.cache_data.clear()
        st.rerun()

# ── Connection gate ──────────────────────────────────────────────────────────
if not connected:
    st.error("Database connection failed. See sidebar for details.")
    st.code("createdb product_analytics\npsql -d product_analytics -f database/schema.sql\npy python/import_to_postgres.py", language="bash")
    st.stop()

# ── Page content ─────────────────────────────────────────────────────────────
st.title("📊 Product Analytics Platform")
st.caption("Real-time e-commerce analytics powered by PostgreSQL")

st.divider()

# Quick KPIs
c1, c2, c3, c4 = st.columns(4)
c1.metric("💰 Total Revenue", f"₹{get_total_revenue():,.0f}")
c2.metric("📦 Total Orders", f"{get_total_orders():,}")
c3.metric("👥 Total Users", f"{get_total_users():,}")
c4.metric("🏷️ Products", f"{get_total_products():,}")

st.divider()

# Navigation cards
st.subheader("Dashboards")
col1, col2, col3, col4, col5 = st.columns(5)
with col1:
    with st.container(border=True):
        st.markdown("**📈 Executive**")
        st.caption("Revenue, KPIs, funnel, top products")
with col2:
    with st.container(border=True):
        st.markdown("**👥 Customers**")
        st.caption("DAU, MAU, retention, sessions")
with col3:
    with st.container(border=True):
        st.markdown("**📦 Products**")
        st.caption("Best sellers, categories, inventory")
with col4:
    with st.container(border=True):
        st.markdown("**💰 Sales**")
        st.caption("Growth, AOV, payment trends")
with col5:
    with st.container(border=True):
        st.markdown("**🔍 SQL Insights**")
        st.caption("Key queries, auto-insights, export")

st.divider()
st.caption("Use the sidebar to navigate between dashboards.")
