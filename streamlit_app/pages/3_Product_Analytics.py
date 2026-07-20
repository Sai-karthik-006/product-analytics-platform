"""
Product Analytics
===================
Top products, category performance, inventory, revenue per product, units sold.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

from database import test_connection, run_query

st.set_page_config(page_title="Product Analytics", page_icon="📦", layout="wide")

COLORS = ["#6366F1", "#10B981", "#F59E0B", "#EF4444", "#8B5CF6",
           "#EC4899", "#06B6D4", "#84CC16", "#F97316", "#14B8A6"]
PL = dict(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
          font=dict(color="#94A3B8", size=11), margin=dict(l=20, r=20, t=30, b=20))


def style(fig, h=360):
    fig.update_layout(**PL, height=h)
    fig.update_xaxes(showgrid=True, gridcolor="rgba(255,255,255,0.05)")
    fig.update_yaxes(showgrid=True, gridcolor="rgba(255,255,255,0.05)")
    return fig


with st.sidebar:
    st.title("📊 Product Analytics")
    st.divider()
    ok, err = test_connection()
    if ok:
        st.success("🟢 Connected")
    else:
        st.error("🔴 Offline"); st.exception(err); st.stop()
    if st.button("🔄 Refresh"):
        st.cache_data.clear(); st.rerun()

st.title("📦 Product Analytics")
st.caption("Product performance, categories, inventory health")
st.divider()

# ── KPIs ─────────────────────────────────────────────────────────────────────
cat_perf = run_query("""
    SELECT p.category, COUNT(DISTINCT p.product_id) AS products,
           COALESCE(SUM(oi.quantity),0) AS units_sold,
           COALESCE(SUM(oi.quantity*oi.unit_price),0) AS revenue,
           ROUND(COALESCE(AVG(oi.unit_price),0)::numeric,0) AS avg_price,
           COUNT(DISTINCT o.order_id) AS orders
    FROM products p
    LEFT JOIN order_items oi ON p.product_id=oi.product_id
    LEFT JOIN orders o ON oi.order_id=o.order_id AND o.payment_status='Paid'
    GROUP BY p.category ORDER BY revenue DESC NULLS LAST
""")

best_sellers = run_query("""
    SELECT p.product_name, p.category, p.price,
           SUM(oi.quantity) AS units_sold, SUM(oi.quantity*oi.unit_price) AS revenue
    FROM order_items oi
    JOIN products p ON oi.product_id=p.product_id
    JOIN orders o ON oi.order_id=o.order_id
    WHERE o.payment_status='Paid'
    GROUP BY p.product_name, p.category, p.price
    ORDER BY units_sold DESC LIMIT 15
""")

total_units = int(cat_perf["units_sold"].sum()) if not cat_perf.empty else 0
total_rev = float(cat_perf["revenue"].sum()) if not cat_perf.empty else 0
n_cats = len(cat_perf) if not cat_perf.empty else 0
top_prod = best_sellers["product_name"].iloc[0] if not best_sellers.empty else "N/A"

c1, c2, c3, c4 = st.columns(4)
c1.metric("📈 Units Sold", f"{total_units:,}")
c2.metric("💰 Product Revenue", f"₹{total_rev:,.0f}")
c3.metric("🗂️ Categories", f"{n_cats}")
c4.metric("🏆 Top Product", top_prod[:25])

st.divider()

# ── Best Sellers ─────────────────────────────────────────────────────────────
st.subheader("🔥 Best-Selling Products (by Units)")
if not best_sellers.empty:
    fig = px.bar(best_sellers, x="units_sold", y="product_name", orientation="h",
                 color="category", color_discrete_sequence=COLORS)
    fig.update_layout(yaxis=dict(categoryorder="total ascending"))
    st.plotly_chart(style(fig, 460), use_container_width=True)

st.divider()

# ── Category Performance ─────────────────────────────────────────────────────
st.subheader("📊 Category Performance")
if not cat_perf.empty:
    col1, col2 = st.columns(2)
    with col1:
        fig = px.bar(cat_perf, x="category", y="revenue", color="category",
                     color_discrete_sequence=COLORS)
        fig.update_layout(showlegend=False, xaxis_title="", yaxis_title="Revenue (₹)")
        st.plotly_chart(style(fig, 320), use_container_width=True)
    with col2:
        fig = px.bar(cat_perf, x="category", y="units_sold", color="category",
                     color_discrete_sequence=COLORS)
        fig.update_layout(showlegend=False, xaxis_title="", yaxis_title="Units Sold")
        st.plotly_chart(style(fig, 320), use_container_width=True)

    st.dataframe(cat_perf.rename(columns={
        "category": "Category", "products": "Products", "units_sold": "Units",
        "revenue": "Revenue (₹)", "avg_price": "Avg Price", "orders": "Orders",
    }), use_container_width=True, hide_index=True)

st.divider()

# ── Inventory Health ─────────────────────────────────────────────────────────
st.subheader("📋 Inventory Health")
inv = run_query("""
    WITH sales AS (
        SELECT oi.product_id, SUM(oi.quantity) AS sold
        FROM order_items oi JOIN orders o ON oi.order_id=o.order_id
        WHERE o.payment_status='Paid' GROUP BY oi.product_id
    )
    SELECT p.category, SUM(p.stock) AS stock, COALESCE(SUM(s.sold),0) AS sold,
           COUNT(p.product_id) AS products
    FROM products p LEFT JOIN sales s ON p.product_id=s.product_id
    GROUP BY p.category ORDER BY stock DESC
""")
if not inv.empty:
    col1, col2 = st.columns([3, 2])
    with col1:
        fig = go.Figure()
        fig.add_trace(go.Bar(x=inv["category"], y=inv["stock"], name="Stock", marker_color="#6366F1"))
        fig.add_trace(go.Bar(x=inv["category"], y=inv["sold"], name="Sold", marker_color="#10B981"))
        fig.update_layout(barmode="group")
        st.plotly_chart(style(fig, 320), use_container_width=True)
    with col2:
        inv_display = inv.copy()
        inv_display["sell_through"] = (inv_display["sold"] / (inv_display["stock"] + inv_display["sold"]) * 100).round(1)
        st.dataframe(inv_display.rename(columns={
            "category": "Category", "stock": "Stock", "sold": "Sold",
            "products": "Products", "sell_through": "Sell-Through %",
        }), use_container_width=True, hide_index=True)

st.divider()

# ── Revenue per Product (Top 20) ────────────────────────────────────────────
st.subheader("💰 Revenue per Product (Top 20)")
rev_prod = run_query("""
    SELECT p.product_name, SUM(oi.quantity*oi.unit_price) AS revenue
    FROM order_items oi JOIN products p ON oi.product_id=p.product_id
    JOIN orders o ON oi.order_id=o.order_id WHERE o.payment_status='Paid'
    GROUP BY p.product_name ORDER BY revenue DESC LIMIT 20
""")
if not rev_prod.empty:
    fig = px.bar(rev_prod, x="revenue", y="product_name", orientation="h",
                 color_discrete_sequence=["#8B5CF6"])
    fig.update_layout(yaxis=dict(categoryorder="total ascending"))
    st.plotly_chart(style(fig, 460), use_container_width=True)
