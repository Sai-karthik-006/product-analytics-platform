"""
Sales Analytics
=================
Revenue, monthly/weekly growth, AOV, payment trends.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

from database import test_connection, run_query

st.set_page_config(page_title="Sales Analytics", page_icon="💰", layout="wide")

COLORS = ["#6366F1", "#10B981", "#F59E0B", "#EF4444", "#8B5CF6"]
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

st.title("💰 Sales Analytics")
st.caption("Revenue growth, order value, and payment channel performance")
st.divider()

# ── Data ─────────────────────────────────────────────────────────────────────
monthly_rev = run_query("""
    WITH m AS (
        SELECT DATE_TRUNC('month',order_date)::date AS month, SUM(total_amount) AS revenue, COUNT(*) AS orders
        FROM orders WHERE payment_status='Paid'
        GROUP BY DATE_TRUNC('month',order_date)
    )
    SELECT month, revenue, orders,
           LAG(revenue) OVER(ORDER BY month) AS prev_rev,
           ROUND((revenue-LAG(revenue) OVER(ORDER BY month))*100.0/NULLIF(LAG(revenue) OVER(ORDER BY month),0),2) AS growth_pct
    FROM m ORDER BY month
""")

weekly_rev = run_query("""
    SELECT DATE_TRUNC('week',order_date)::date AS week, SUM(total_amount) AS revenue, COUNT(*) AS orders
    FROM orders WHERE payment_status='Paid'
    GROUP BY DATE_TRUNC('week',order_date) ORDER BY week
""")

aov_df = run_query("""
    SELECT DATE_TRUNC('month',order_date)::date AS month, ROUND(AVG(total_amount)::numeric,0) AS aov, COUNT(*) AS orders
    FROM orders WHERE payment_status='Paid'
    GROUP BY DATE_TRUNC('month',order_date) ORDER BY month
""")

pay_monthly = run_query("""
    SELECT DATE_TRUNC('month',order_date)::date AS month, payment_method,
           COUNT(*) AS orders, SUM(total_amount) AS revenue
    FROM orders WHERE payment_status='Paid'
    GROUP BY DATE_TRUNC('month',order_date), payment_method ORDER BY month
""")

# ── KPIs ─────────────────────────────────────────────────────────────────────
latest_rev = float(monthly_rev["revenue"].iloc[-1]) if not monthly_rev.empty else 0
growth = float(monthly_rev["growth_pct"].iloc[-1]) if not monthly_rev.empty and monthly_rev["growth_pct"].iloc[-1] else 0
avg_aov = float(aov_df["aov"].mean()) if not aov_df.empty else 0
total_months = len(monthly_rev) if not monthly_rev.empty else 0
total_rev = float(monthly_rev["revenue"].sum()) if not monthly_rev.empty else 0

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("💰 Total Revenue", f"₹{total_rev:,.0f}")
c2.metric("📅 Latest Month", f"₹{latest_rev:,.0f}", delta=f"{growth:+.1f}%")
c3.metric("🧾 Avg Order Value", f"₹{avg_aov:,.0f}")
c4.metric("📈 Growth (MoM)", f"{growth:+.1f}%")
c5.metric("📆 Months", f"{total_months}")

st.divider()

# ── Monthly Revenue + Growth (Dual Axis) ─────────────────────────────────────
st.subheader("📈 Monthly Revenue & Growth")
if not monthly_rev.empty:
    fig = go.Figure()
    fig.add_trace(go.Bar(x=monthly_rev["month"], y=monthly_rev["revenue"],
                         name="Revenue", marker_color="#6366F1", opacity=0.8, yaxis="y"))
    fig.add_trace(go.Scatter(x=monthly_rev["month"], y=monthly_rev["growth_pct"],
                             name="Growth %", mode="lines+markers",
                             line=dict(color="#F59E0B", width=2.5), marker=dict(size=4), yaxis="y2"))
    fig.update_layout(
        yaxis=dict(title="Revenue (₹)", side="left", showgrid=True, gridcolor="rgba(255,255,255,0.05)"),
        yaxis2=dict(title="Growth %", side="right", overlaying="y", showgrid=False),
        legend=dict(orientation="h", y=-0.15, x=0.5, xanchor="center"),
        **PL, height=380,
    )
    st.plotly_chart(fig, use_container_width=True)

st.divider()

# ── Weekly Revenue ───────────────────────────────────────────────────────────
st.subheader("📊 Weekly Revenue")
if not weekly_rev.empty:
    fig = go.Figure(go.Scatter(x=weekly_rev["week"], y=weekly_rev["revenue"],
                               mode="lines", fill="tozeroy",
                               line=dict(color="#10B981", width=1.5),
                               fillcolor="rgba(16,185,129,0.08)"))
    st.plotly_chart(style(fig, 300), use_container_width=True)

st.divider()

# ── AOV + Payment Trends ────────────────────────────────────────────────────
col1, col2 = st.columns(2)

with col1:
    st.subheader("🧾 Average Order Value")
    if not aov_df.empty:
        fig = go.Figure(go.Scatter(x=aov_df["month"], y=aov_df["aov"],
                                   mode="lines+markers", line=dict(color="#8B5CF6", width=2.5),
                                   marker=dict(size=4), fill="tozeroy", fillcolor="rgba(139,92,246,0.06)"))
        st.plotly_chart(style(fig, 300), use_container_width=True)

with col2:
    st.subheader("💳 Payment Method Trends")
    if not pay_monthly.empty:
        fig = px.area(pay_monthly, x="month", y="revenue", color="payment_method",
                      color_discrete_sequence=COLORS)
        st.plotly_chart(style(fig, 300), use_container_width=True)

st.divider()

# ── Payment breakdown table ──────────────────────────────────────────────────
st.subheader("💳 Payment Summary")
pay_summary = run_query("""
    SELECT payment_method AS "Method", COUNT(*) AS "Orders",
           SUM(total_amount) AS "Revenue (₹)", ROUND(AVG(total_amount)::numeric,0) AS "Avg (₹)"
    FROM orders WHERE payment_status='Paid'
    GROUP BY payment_method ORDER BY "Revenue (₹)" DESC
""")
if not pay_summary.empty:
    col1, col2 = st.columns([2, 1])
    with col1:
        fig = px.pie(pay_summary, values="Orders", names="Method", hole=0.5,
                     color_discrete_sequence=COLORS)
        fig.update_traces(textposition="outside", textinfo="label+percent", textfont_size=10)
        fig.update_layout(showlegend=False)
        st.plotly_chart(style(fig, 320), use_container_width=True)
    with col2:
        st.dataframe(pay_summary, use_container_width=True, hide_index=True)
