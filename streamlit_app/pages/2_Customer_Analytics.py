"""
Customer Analytics
====================
DAU, WAU, MAU, retention, new vs returning, session duration, growth, cities.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

from database import test_connection, run_query

st.set_page_config(page_title="Customer Analytics", page_icon="👥", layout="wide")

COLORS = ["#6366F1", "#10B981", "#F59E0B", "#EF4444", "#8B5CF6", "#06B6D4"]
PL = dict(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
          font=dict(color="#94A3B8", size=11), margin=dict(l=20, r=20, t=30, b=20))


def style(fig, h=340):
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

st.title("👥 Customer Analytics")
st.caption("User engagement, retention, and geographic distribution")
st.divider()

# ── KPIs ─────────────────────────────────────────────────────────────────────
dau_df = run_query("""
    SELECT DATE(event_time) AS d, COUNT(DISTINCT user_id) AS dau
    FROM events GROUP BY DATE(event_time) ORDER BY d
""")
wau_df = run_query("""
    SELECT DATE_TRUNC('week',event_time)::date AS w, COUNT(DISTINCT user_id) AS wau
    FROM events GROUP BY DATE_TRUNC('week',event_time) ORDER BY w
""")
mau_df = run_query("""
    SELECT DATE_TRUNC('month',event_time)::date AS m, COUNT(DISTINCT user_id) AS mau
    FROM events GROUP BY DATE_TRUNC('month',event_time) ORDER BY m
""")
total_users = run_query("SELECT COUNT(*) AS c FROM users")

latest_dau = int(dau_df["dau"].iloc[-1]) if not dau_df.empty else 0
latest_wau = int(wau_df["wau"].iloc[-1]) if not wau_df.empty else 0
latest_mau = int(mau_df["mau"].iloc[-1]) if not mau_df.empty else 0
avg_dau = int(dau_df["dau"].mean()) if not dau_df.empty else 0
t_users = int(total_users["c"].iloc[0]) if not total_users.empty else 0
stickiness = round(avg_dau / latest_mau * 100, 1) if latest_mau > 0 else 0

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("📅 DAU", f"{latest_dau:,}")
c2.metric("📆 WAU", f"{latest_wau:,}")
c3.metric("🗓️ MAU", f"{latest_mau:,}")
c4.metric("👥 Total Users", f"{t_users:,}")
c5.metric("📌 Stickiness", f"{stickiness}%")

st.divider()

# ── DAU / WAU / MAU Tabs ────────────────────────────────────────────────────
tab1, tab2, tab3 = st.tabs(["Daily Active", "Weekly Active", "Monthly Active"])

with tab1:
    if not dau_df.empty:
        fig = go.Figure(go.Scatter(x=dau_df["d"], y=dau_df["dau"], mode="lines",
                                   line=dict(color="#6366F1", width=1.5),
                                   fill="tozeroy", fillcolor="rgba(99,102,241,0.06)"))
        st.plotly_chart(style(fig, 300), use_container_width=True)

with tab2:
    if not wau_df.empty:
        fig = px.bar(wau_df, x="w", y="wau", color_discrete_sequence=["#10B981"])
        st.plotly_chart(style(fig, 300), use_container_width=True)

with tab3:
    if not mau_df.empty:
        fig = px.bar(mau_df, x="m", y="mau", color_discrete_sequence=["#F59E0B"])
        st.plotly_chart(style(fig, 300), use_container_width=True)

st.divider()

# ── New vs Returning ─────────────────────────────────────────────────────────
st.subheader("🔄 New vs Returning Users")
nvr = run_query("""
    WITH fa AS (SELECT user_id, MIN(DATE(event_time)) AS first_date FROM events GROUP BY user_id)
    SELECT DATE_TRUNC('month',e.event_time)::date AS month,
           COUNT(DISTINCT CASE WHEN DATE_TRUNC('month',fa.first_date)=DATE_TRUNC('month',e.event_time) THEN e.user_id END) AS new_users,
           COUNT(DISTINCT CASE WHEN DATE_TRUNC('month',fa.first_date)<DATE_TRUNC('month',e.event_time) THEN e.user_id END) AS returning_users
    FROM events e JOIN fa ON e.user_id=fa.user_id
    GROUP BY DATE_TRUNC('month',e.event_time) ORDER BY month
""")
if not nvr.empty:
    fig = go.Figure()
    fig.add_trace(go.Bar(x=nvr["month"], y=nvr["new_users"], name="New", marker_color="#6366F1"))
    fig.add_trace(go.Bar(x=nvr["month"], y=nvr["returning_users"], name="Returning", marker_color="#10B981"))
    fig.update_layout(barmode="stack")
    st.plotly_chart(style(fig, 320), use_container_width=True)

st.divider()

# ── Session Duration + Signup Growth + Locations ─────────────────────────────
col1, col2 = st.columns(2)

with col1:
    st.subheader("⏱️ Session Duration")
    dur = run_query("""
        WITH b AS (
            SELECT CASE
                WHEN EXTRACT(EPOCH FROM(logout_time-login_time))/60<5 THEN '0-5 min'
                WHEN EXTRACT(EPOCH FROM(logout_time-login_time))/60<15 THEN '5-15 min'
                WHEN EXTRACT(EPOCH FROM(logout_time-login_time))/60<30 THEN '15-30 min'
                WHEN EXTRACT(EPOCH FROM(logout_time-login_time))/60<60 THEN '30-60 min'
                ELSE '60+ min' END AS bucket,
            CASE
                WHEN EXTRACT(EPOCH FROM(logout_time-login_time))/60<5 THEN 1
                WHEN EXTRACT(EPOCH FROM(logout_time-login_time))/60<15 THEN 2
                WHEN EXTRACT(EPOCH FROM(logout_time-login_time))/60<30 THEN 3
                WHEN EXTRACT(EPOCH FROM(logout_time-login_time))/60<60 THEN 4
                ELSE 5 END AS s
            FROM sessions)
        SELECT bucket, COUNT(*) AS sessions, s FROM b GROUP BY bucket, s ORDER BY s
    """)
    if not dur.empty:
        fig = px.bar(dur, x="bucket", y="sessions", color_discrete_sequence=["#F59E0B"])
        st.plotly_chart(style(fig, 300), use_container_width=True)

with col2:
    st.subheader("📈 User Signup Growth")
    growth = run_query("""
        SELECT DATE_TRUNC('month',signup_date)::date AS month, COUNT(*) AS signups
        FROM users GROUP BY DATE_TRUNC('month',signup_date) ORDER BY month
    """)
    if not growth.empty:
        fig = go.Figure(go.Scatter(x=growth["month"], y=growth["signups"],
                                   mode="lines+markers", line=dict(color="#8B5CF6", width=2),
                                   marker=dict(size=4), fill="tozeroy", fillcolor="rgba(139,92,246,0.08)"))
        st.plotly_chart(style(fig, 300), use_container_width=True)

st.divider()

# ── Cities ───────────────────────────────────────────────────────────────────
st.subheader("📍 Customer Locations")
cities = run_query("""
    SELECT u.city, COUNT(DISTINCT u.user_id) AS users, COALESCE(SUM(o.total_amount),0) AS revenue
    FROM users u LEFT JOIN orders o ON u.user_id=o.user_id AND o.payment_status='Paid'
    GROUP BY u.city ORDER BY revenue DESC
""")
if not cities.empty:
    col1, col2 = st.columns(2)
    with col1:
        fig = px.bar(cities, x="revenue", y="city", orientation="h", color_discrete_sequence=["#06B6D4"])
        fig.update_layout(yaxis=dict(categoryorder="total ascending"))
        st.plotly_chart(style(fig, 320), use_container_width=True)
    with col2:
        fig = px.bar(cities, x="users", y="city", orientation="h", color_discrete_sequence=["#EC4899"])
        fig.update_layout(yaxis=dict(categoryorder="total ascending"))
        st.plotly_chart(style(fig, 320), use_container_width=True)
