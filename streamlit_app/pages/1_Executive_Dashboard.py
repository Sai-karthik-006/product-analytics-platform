"""
Executive Dashboard — Full Featured
======================================
Filters, 8 KPIs, revenue trend, categories, top products, payments,
monthly orders, locations, sales funnel, recent orders, insights panel.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from datetime import date
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

from database import test_connection, run_query

# ── Config ───────────────────────────────────────────────────────────────────
st.set_page_config(page_title="Executive Dashboard", page_icon="📈", layout="wide")

COLORS = ["#6366F1", "#10B981", "#F59E0B", "#EF4444", "#8B5CF6",
           "#EC4899", "#06B6D4", "#84CC16", "#F97316", "#14B8A6"]

PLOTLY_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    font=dict(color="#94A3B8", size=11), margin=dict(l=20, r=20, t=30, b=20),
)


def style(fig, h=360):
    fig.update_layout(**PLOTLY_LAYOUT, height=h)
    fig.update_xaxes(showgrid=True, gridcolor="rgba(255,255,255,0.05)")
    fig.update_yaxes(showgrid=True, gridcolor="rgba(255,255,255,0.05)")
    return fig


# ── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("📊 Product Analytics")
    st.divider()
    connected, err = test_connection()
    if connected:
        st.success("🟢 Connected")
    else:
        st.error("🔴 Offline")
        st.exception(err)
        st.stop()

    if st.button("🔄 Refresh"):
        st.cache_data.clear()
        st.rerun()

    # ── Insights Panel ───────────────────────────────────────────────────────
    st.divider()
    st.subheader("💡 Key Insights")

    insights = run_query("""
        SELECT
            (SELECT p.category FROM order_items oi
             JOIN products p ON oi.product_id = p.product_id
             JOIN orders o ON oi.order_id = o.order_id
             WHERE o.payment_status='Paid'
             GROUP BY p.category ORDER BY SUM(oi.quantity*oi.unit_price) DESC LIMIT 1) AS top_category,
            (SELECT p.product_name FROM order_items oi
             JOIN products p ON oi.product_id = p.product_id
             JOIN orders o ON oi.order_id = o.order_id
             WHERE o.payment_status='Paid'
             GROUP BY p.product_name ORDER BY SUM(oi.quantity) DESC LIMIT 1) AS top_product,
            (SELECT ROUND(AVG(total_amount)::numeric,0) FROM orders WHERE payment_status='Paid') AS aov,
            (SELECT TO_CHAR(DATE_TRUNC('month',order_date),'Mon YYYY') FROM orders
             WHERE payment_status='Paid' GROUP BY DATE_TRUNC('month',order_date)
             ORDER BY SUM(total_amount) DESC LIMIT 1) AS top_month,
            (SELECT city FROM users GROUP BY city ORDER BY COUNT(*) DESC LIMIT 1) AS top_city
    """)
    if not insights.empty:
        r = insights.iloc[0]
        st.metric("🏆 Top Category", r["top_category"] or "N/A")
        st.metric("⭐ Best Seller", (r["top_product"] or "N/A")[:28])
        st.metric("💳 Avg Order Value", f"₹{r['aov']:,.0f}" if r["aov"] else "N/A")
        st.metric("📅 Best Month", r["top_month"] or "N/A")
        st.metric("📍 Top City", r["top_city"] or "N/A")

# ── Title ────────────────────────────────────────────────────────────────────
st.title("📈 Executive Dashboard")
st.caption("Full business overview with interactive filters")

# ══════════════════════════════════════════════════════════════════════════════
# GLOBAL FILTER BAR (always visible, not inside expander)
# ══════════════════════════════════════════════════════════════════════════════

@st.cache_data(ttl=600)
def load_filters():
    cats = run_query("SELECT DISTINCT category FROM products ORDER BY category")
    pms = run_query("SELECT DISTINCT payment_method FROM orders ORDER BY payment_method")
    cities = run_query("SELECT DISTINCT city FROM users ORDER BY city")
    dr = run_query("SELECT MIN(order_date) AS mn, MAX(order_date) AS mx FROM orders")
    return cats, pms, cities, dr

cats_df, pms_df, cities_df, dr_df = load_filters()

st.markdown("#### 🔍 Filters")
fc1, fc2, fc3, fc4, fc5, fc6 = st.columns([2, 1.5, 1.5, 1.5, 1, 1])

with fc1:
    mn = dr_df["mn"].iloc[0] if not dr_df.empty else date(2024, 1, 1)
    mx = dr_df["mx"].iloc[0] if not dr_df.empty else date(2024, 12, 31)
    date_range = st.date_input("Date Range", value=(mn, mx), min_value=mn, max_value=mx)

with fc2:
    sel_cats = st.multiselect("Category", cats_df["category"].tolist() if not cats_df.empty else [])

with fc3:
    sel_pms = st.multiselect("Payment", pms_df["payment_method"].tolist() if not pms_df.empty else [])

with fc4:
    sel_cities = st.multiselect("City", cities_df["city"].tolist() if not cities_df.empty else [])

with fc5:
    if st.button("✅ Apply", type="primary", use_container_width=True):
        pass  # Filters auto-apply via variable reads below

with fc6:
    if st.button("🔄 Reset", use_container_width=True):
        st.rerun()

st.divider()


# ── Build dynamic WHERE ──────────────────────────────────────────────────────
def build_where():
    conds = ["o.payment_status = 'Paid'"]
    params = {}
    if isinstance(date_range, tuple) and len(date_range) == 2:
        conds.append("o.order_date >= :d1 AND o.order_date <= :d2")
        params["d1"] = str(date_range[0])
        params["d2"] = str(date_range[1])
    if sel_cats:
        ph = ",".join(f":c{i}" for i in range(len(sel_cats)))
        conds.append(f"p.category IN ({ph})")
        params.update({f"c{i}": v for i, v in enumerate(sel_cats)})
    if sel_pms:
        ph = ",".join(f":pm{i}" for i in range(len(sel_pms)))
        conds.append(f"o.payment_method IN ({ph})")
        params.update({f"pm{i}": v for i, v in enumerate(sel_pms)})
    if sel_cities:
        ph = ",".join(f":ct{i}" for i in range(len(sel_cities)))
        conds.append(f"u.city IN ({ph})")
        params.update({f"ct{i}": v for i, v in enumerate(sel_cities)})
    return " AND ".join(conds), params

where, params = build_where()

# simple date-only where for order-only queries
def date_where():
    c = ["payment_status = 'Paid'"]
    p = {}
    if isinstance(date_range, tuple) and len(date_range) == 2:
        c.append("order_date >= :d1 AND order_date <= :d2")
        p["d1"] = str(date_range[0])
        p["d2"] = str(date_range[1])
    return " AND ".join(c), p


# ══════════════════════════════════════════════════════════════════════════════
# ROW 1: 8 KPI CARDS
# ══════════════════════════════════════════════════════════════════════════════

kpi = run_query(f"""
    SELECT
        COALESCE(SUM(o.total_amount),0) AS revenue,
        COUNT(DISTINCT o.order_id) AS orders,
        ROUND(AVG(o.total_amount)::numeric,0) AS aov
    FROM orders o
    JOIN order_items oi ON o.order_id = oi.order_id
    JOIN products p ON oi.product_id = p.product_id
    JOIN users u ON o.user_id = u.user_id
    WHERE {where}
""", params)

rev = float(kpi["revenue"].iloc[0]) if not kpi.empty else 0
ords = int(kpi["orders"].iloc[0]) if not kpi.empty else 0
aov = float(kpi["aov"].iloc[0]) if not kpi.empty and kpi["aov"].iloc[0] else 0

users_cnt = run_query("SELECT COUNT(*) AS c FROM users")
prods_cnt = run_query("SELECT COUNT(*) AS c FROM products")
total_users = int(users_cnt["c"].iloc[0]) if not users_cnt.empty else 0
total_prods = int(prods_cnt["c"].iloc[0]) if not prods_cnt.empty else 0

# Conversion & returning
funnel_raw = run_query("""
    SELECT event_name, COUNT(DISTINCT user_id) AS u
    FROM events WHERE event_name IN ('Login','Purchase')
    GROUP BY event_name
""")
logins = int(funnel_raw.loc[funnel_raw["event_name"] == "Login", "u"].iloc[0]) if not funnel_raw.empty and "Login" in funnel_raw["event_name"].values else 1
purchases = int(funnel_raw.loc[funnel_raw["event_name"] == "Purchase", "u"].iloc[0]) if not funnel_raw.empty and "Purchase" in funnel_raw["event_name"].values else 0
conv_rate = round(purchases / logins * 100, 1) if logins > 0 else 0

repeat_df = run_query("""
    SELECT COUNT(*) AS c FROM (
        SELECT user_id FROM orders WHERE payment_status='Paid' GROUP BY user_id HAVING COUNT(*)>1
    ) t
""")
repeats = int(repeat_df["c"].iloc[0]) if not repeat_df.empty else 0
buyers_df = run_query("SELECT COUNT(DISTINCT user_id) AS c FROM orders WHERE payment_status='Paid'")
total_buyers = int(buyers_df["c"].iloc[0]) if not buyers_df.empty else 1
returning_pct = round(repeats / total_buyers * 100, 1)

# Growth
growth_df = run_query("""
    WITH m AS (
        SELECT DATE_TRUNC('month',order_date) AS mo, SUM(total_amount) AS r
        FROM orders WHERE payment_status='Paid'
        GROUP BY DATE_TRUNC('month',order_date) ORDER BY mo DESC LIMIT 2
    )
    SELECT * FROM m ORDER BY mo
""")
if len(growth_df) == 2:
    prev_r = float(growth_df["r"].iloc[0])
    curr_r = float(growth_df["r"].iloc[1])
    growth_pct = round((curr_r - prev_r) / prev_r * 100, 1) if prev_r > 0 else 0
else:
    growth_pct = 0

r1, r2, r3, r4 = st.columns(4)
r1.metric("💰 Revenue", f"₹{rev:,.0f}")
r2.metric("📦 Orders", f"{ords:,}")
r3.metric("👥 Users", f"{total_users:,}")
r4.metric("🏷️ Products", f"{total_prods:,}")

r5, r6, r7, r8 = st.columns(4)
r5.metric("🧾 Avg Order Value", f"₹{aov:,.0f}")
r6.metric("🎯 Conversion Rate", f"{conv_rate}%")
r7.metric("🔁 Returning Users", f"{returning_pct}%")
r8.metric("📈 Revenue Growth", f"{growth_pct:+.1f}%")

st.divider()

# ══════════════════════════════════════════════════════════════════════════════
# ROW 2: Revenue Trend + Revenue by Category
# ══════════════════════════════════════════════════════════════════════════════

col_l, col_r = st.columns([3, 2])

with col_l:
    st.subheader("📉 Revenue Trend")
    dw, dp = date_where()
    rev_trend = run_query(f"""
        SELECT DATE_TRUNC('month',order_date)::date AS month, SUM(total_amount) AS revenue
        FROM orders WHERE {dw}
        GROUP BY DATE_TRUNC('month',order_date) ORDER BY month
    """, dp)
    if not rev_trend.empty:
        fig = go.Figure(go.Scatter(
            x=rev_trend["month"], y=rev_trend["revenue"],
            mode="lines+markers", line=dict(color="#6366F1", width=2.5),
            marker=dict(size=4), fill="tozeroy", fillcolor="rgba(99,102,241,0.08)",
        ))
        st.plotly_chart(style(fig, 320), use_container_width=True)
    else:
        st.info("No data for selected filters.")

with col_r:
    st.subheader("🗂️ Revenue by Category")
    cat_rev = run_query(f"""
        SELECT p.category, SUM(oi.quantity*oi.unit_price) AS revenue
        FROM order_items oi
        JOIN products p ON oi.product_id=p.product_id
        JOIN orders o ON oi.order_id=o.order_id
        JOIN users u ON o.user_id=u.user_id
        WHERE {where}
        GROUP BY p.category ORDER BY revenue DESC
    """, params)
    if not cat_rev.empty:
        fig = px.bar(cat_rev, x="revenue", y="category", orientation="h",
                     color="category", color_discrete_sequence=COLORS)
        fig.update_layout(yaxis=dict(categoryorder="total ascending"), showlegend=False)
        st.plotly_chart(style(fig, 320), use_container_width=True)
    else:
        st.info("No data.")

st.divider()

# ══════════════════════════════════════════════════════════════════════════════
# ROW 3: Top Products + Payment Donut
# ══════════════════════════════════════════════════════════════════════════════

col_l, col_r = st.columns([3, 2])

with col_l:
    st.subheader("🏆 Top 10 Products")
    top_p = run_query(f"""
        SELECT p.product_name, p.category, SUM(oi.quantity*oi.unit_price) AS revenue
        FROM order_items oi
        JOIN products p ON oi.product_id=p.product_id
        JOIN orders o ON oi.order_id=o.order_id
        JOIN users u ON o.user_id=u.user_id
        WHERE {where}
        GROUP BY p.product_name, p.category ORDER BY revenue DESC LIMIT 10
    """, params)
    if not top_p.empty:
        fig = px.bar(top_p, x="revenue", y="product_name", orientation="h",
                     color="category", color_discrete_sequence=COLORS)
        fig.update_layout(yaxis=dict(categoryorder="total ascending"))
        st.plotly_chart(style(fig, 380), use_container_width=True)
    else:
        st.info("No data.")

with col_r:
    st.subheader("💳 Payment Distribution")
    dw, dp = date_where()
    pay = run_query(f"""
        SELECT payment_method, COUNT(*) AS orders FROM orders
        WHERE {dw}
        GROUP BY payment_method ORDER BY orders DESC
    """, dp)
    if not pay.empty:
        fig = px.pie(pay, values="orders", names="payment_method",
                     hole=0.5, color_discrete_sequence=COLORS)
        fig.update_traces(textposition="outside", textinfo="label+percent", textfont_size=10)
        fig.update_layout(showlegend=False)
        st.plotly_chart(style(fig, 380), use_container_width=True)
    else:
        st.info("No data.")

st.divider()

# ══════════════════════════════════════════════════════════════════════════════
# ROW 4: Monthly Orders + Customer Locations
# ══════════════════════════════════════════════════════════════════════════════

col_l, col_r = st.columns(2)

with col_l:
    st.subheader("📊 Monthly Orders")
    dw, dp = date_where()
    mo = run_query(f"""
        SELECT DATE_TRUNC('month',order_date)::date AS month, COUNT(*) AS orders
        FROM orders WHERE {dw}
        GROUP BY DATE_TRUNC('month',order_date) ORDER BY month
    """, dp)
    if not mo.empty:
        fig = go.Figure(go.Scatter(
            x=mo["month"], y=mo["orders"], mode="lines", fill="tozeroy",
            line=dict(color="#10B981", width=2), fillcolor="rgba(16,185,129,0.1)",
        ))
        st.plotly_chart(style(fig, 300), use_container_width=True)
    else:
        st.info("No data.")

with col_r:
    st.subheader("📍 Customer Locations")
    loc = run_query("""
        SELECT u.city, COALESCE(SUM(o.total_amount),0) AS revenue
        FROM users u LEFT JOIN orders o ON u.user_id=o.user_id AND o.payment_status='Paid'
        GROUP BY u.city ORDER BY revenue DESC
    """)
    if not loc.empty:
        fig = px.bar(loc, x="revenue", y="city", orientation="h",
                     color_discrete_sequence=["#06B6D4"])
        fig.update_layout(yaxis=dict(categoryorder="total ascending"))
        st.plotly_chart(style(fig, 300), use_container_width=True)
    else:
        st.info("No data.")

st.divider()

# ══════════════════════════════════════════════════════════════════════════════
# ROW 5: Sales Funnel
# ══════════════════════════════════════════════════════════════════════════════

st.subheader("🔻 Sales Funnel")
funnel = run_query("""
    SELECT event_name, COUNT(DISTINCT user_id) AS users
    FROM events
    WHERE event_name IN ('Login','Search','View Product','Add To Cart','Checkout','Purchase')
    GROUP BY event_name
""")
if not funnel.empty:
    order_map = {'Login':0,'Search':1,'View Product':2,'Add To Cart':3,'Checkout':4,'Purchase':5}
    funnel["sort"] = funnel["event_name"].map(order_map)
    funnel = funnel.sort_values("sort")
    fig = go.Figure(go.Funnel(
        y=funnel["event_name"], x=funnel["users"],
        textinfo="value+percent initial",
        marker=dict(color=COLORS[:len(funnel)]),
        connector=dict(line=dict(color="rgba(255,255,255,0.1)", width=1)),
    ))
    st.plotly_chart(style(fig, 340), use_container_width=True)
else:
    st.info("No funnel data.")

st.divider()

# ══════════════════════════════════════════════════════════════════════════════
# ROW 6: Recent Orders
# ══════════════════════════════════════════════════════════════════════════════

st.subheader("📋 Recent Orders")
recent = run_query("""
    SELECT o.order_id AS "Order ID", u.full_name AS "Customer",
           o.payment_method AS "Payment", o.payment_status AS "Status",
           o.total_amount AS "Amount (₹)", o.order_date AS "Date"
    FROM orders o JOIN users u ON o.user_id=u.user_id
    ORDER BY o.order_date DESC LIMIT 25
""")
if not recent.empty:
    st.dataframe(recent, use_container_width=True, hide_index=True,
                 column_config={
                     "Amount (₹)": st.column_config.NumberColumn(format="₹%.0f"),
                     "Date": st.column_config.DateColumn(format="YYYY-MM-DD"),
                 })
else:
    st.info("No orders.")
