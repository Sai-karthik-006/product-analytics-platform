"""
SQL Insights & Auto-Generated Business Observations
======================================================
Runs key analytics queries, shows results, generates natural-language insights,
and allows CSV export.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st
import pandas as pd

from database import test_connection, run_query

st.set_page_config(page_title="SQL Insights", page_icon="🔍", layout="wide")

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

st.title("🔍 SQL Insights")
st.caption("Automated business observations generated from live PostgreSQL data")
st.divider()

# ══════════════════════════════════════════════════════════════════════════════
# AUTO-GENERATED KEY INSIGHTS
# ══════════════════════════════════════════════════════════════════════════════

st.subheader("💡 Key Business Insights")
st.caption("Auto-generated from your data — no manual analysis needed")

@st.cache_data(ttl=300)
def generate_insights():
    """Run analytics queries and produce human-readable insights."""
    observations = []

    # 1. Revenue growth MoM
    growth = run_query("""
        WITH m AS (
            SELECT DATE_TRUNC('month',order_date) AS mo, SUM(total_amount) AS r
            FROM orders WHERE payment_status='Paid'
            GROUP BY DATE_TRUNC('month',order_date) ORDER BY mo DESC LIMIT 2
        ) SELECT * FROM m ORDER BY mo
    """)
    if len(growth) == 2:
        prev, curr = float(growth["r"].iloc[0]), float(growth["r"].iloc[1])
        pct = round((curr - prev) / prev * 100, 1) if prev > 0 else 0
        direction = "increased" if pct > 0 else "decreased"
        observations.append(f"📈 Revenue {direction} **{abs(pct)}%** compared to the previous month.")

    # 2. Top category contribution
    top_cat = run_query("""
        SELECT p.category, SUM(oi.quantity*oi.unit_price) AS rev
        FROM order_items oi JOIN products p ON oi.product_id=p.product_id
        JOIN orders o ON oi.order_id=o.order_id WHERE o.payment_status='Paid'
        GROUP BY p.category ORDER BY rev DESC LIMIT 1
    """)
    total_rev = run_query("SELECT SUM(total_amount) AS r FROM orders WHERE payment_status='Paid'")
    if not top_cat.empty and not total_rev.empty:
        cat_name = top_cat["category"].iloc[0]
        cat_share = round(float(top_cat["rev"].iloc[0]) / float(total_rev["r"].iloc[0]) * 100, 0)
        observations.append(f"🛒 **{cat_name}** generated **{cat_share:.0f}%** of total revenue.")

    # 3. Returning customers
    repeat = run_query("""
        SELECT COUNT(*) AS c FROM (
            SELECT user_id FROM orders WHERE payment_status='Paid' GROUP BY user_id HAVING COUNT(*)>1
        ) t
    """)
    total_buyers = run_query("SELECT COUNT(DISTINCT user_id) AS c FROM orders WHERE payment_status='Paid'")
    if not repeat.empty and not total_buyers.empty:
        r_pct = round(int(repeat["c"].iloc[0]) / int(total_buyers["c"].iloc[0]) * 100, 0)
        observations.append(f"👥 Returning customers contributed **{r_pct:.0f}%** of all buyers.")

    # 4. Top payment method
    top_pm = run_query("""
        SELECT payment_method, COUNT(*) AS c FROM orders WHERE payment_status='Paid'
        GROUP BY payment_method ORDER BY c DESC LIMIT 1
    """)
    if not top_pm.empty:
        pm = top_pm["payment_method"].iloc[0]
        observations.append(f"💳 **{pm}** is the most-used payment method.")

    # 5. Best selling product
    top_prod = run_query("""
        SELECT p.product_name, SUM(oi.quantity) AS qty
        FROM order_items oi JOIN products p ON oi.product_id=p.product_id
        JOIN orders o ON oi.order_id=o.order_id WHERE o.payment_status='Paid'
        GROUP BY p.product_name ORDER BY qty DESC LIMIT 1
    """)
    if not top_prod.empty:
        observations.append(f"⭐ **{top_prod['product_name'].iloc[0]}** is the highest-selling product by units.")

    # 6. Conversion rate
    funnel = run_query("""
        SELECT event_name, COUNT(DISTINCT user_id) AS u FROM events
        WHERE event_name IN ('Login','Purchase') GROUP BY event_name
    """)
    if not funnel.empty and "Login" in funnel["event_name"].values and "Purchase" in funnel["event_name"].values:
        logins = int(funnel.loc[funnel["event_name"]=="Login","u"].iloc[0])
        purchases = int(funnel.loc[funnel["event_name"]=="Purchase","u"].iloc[0])
        conv = round(purchases / logins * 100, 1) if logins > 0 else 0
        observations.append(f"🎯 Overall conversion rate (Login → Purchase) is **{conv}%**.")

    # 7. Top city
    top_city = run_query("""
        SELECT u.city, SUM(o.total_amount) AS rev
        FROM users u JOIN orders o ON u.user_id=o.user_id WHERE o.payment_status='Paid'
        GROUP BY u.city ORDER BY rev DESC LIMIT 1
    """)
    if not top_city.empty:
        observations.append(f"📍 **{top_city['city'].iloc[0]}** is the highest-revenue city.")

    # 8. AOV
    aov = run_query("SELECT ROUND(AVG(total_amount)::numeric,0) AS aov FROM orders WHERE payment_status='Paid'")
    if not aov.empty and aov["aov"].iloc[0]:
        observations.append(f"🧾 Average order value is **₹{int(aov['aov'].iloc[0]):,}**.")

    return observations

insights = generate_insights()
for insight in insights:
    st.markdown(insight)

st.divider()

# ══════════════════════════════════════════════════════════════════════════════
# KEY SQL QUERY RESULTS WITH EXPORT
# ══════════════════════════════════════════════════════════════════════════════

st.subheader("📊 Analytics Query Results")

queries = {
    "Monthly Revenue": """
        SELECT DATE_TRUNC('month',order_date)::date AS "Month", SUM(total_amount) AS "Revenue (₹)", COUNT(*) AS "Orders"
        FROM orders WHERE payment_status='Paid'
        GROUP BY DATE_TRUNC('month',order_date) ORDER BY "Month"
    """,
    "Top 10 Products": """
        SELECT p.product_name AS "Product", p.category AS "Category",
               SUM(oi.quantity) AS "Units Sold", SUM(oi.quantity*oi.unit_price) AS "Revenue (₹)"
        FROM order_items oi JOIN products p ON oi.product_id=p.product_id
        JOIN orders o ON oi.order_id=o.order_id WHERE o.payment_status='Paid'
        GROUP BY p.product_name, p.category ORDER BY "Revenue (₹)" DESC LIMIT 10
    """,
    "Category Performance": """
        SELECT p.category AS "Category", COUNT(DISTINCT p.product_id) AS "Products",
               SUM(oi.quantity) AS "Units", SUM(oi.quantity*oi.unit_price) AS "Revenue (₹)"
        FROM products p
        LEFT JOIN order_items oi ON p.product_id=oi.product_id
        LEFT JOIN orders o ON oi.order_id=o.order_id AND o.payment_status='Paid'
        GROUP BY p.category ORDER BY "Revenue (₹)" DESC NULLS LAST
    """,
    "Payment Methods": """
        SELECT payment_method AS "Method", COUNT(*) AS "Orders",
               SUM(total_amount) AS "Revenue (₹)", ROUND(AVG(total_amount)::numeric,0) AS "AOV (₹)"
        FROM orders WHERE payment_status='Paid'
        GROUP BY payment_method ORDER BY "Revenue (₹)" DESC
    """,
    "City Revenue": """
        SELECT u.city AS "City", COUNT(DISTINCT u.user_id) AS "Users",
               COUNT(DISTINCT o.order_id) AS "Orders", COALESCE(SUM(o.total_amount),0) AS "Revenue (₹)"
        FROM users u LEFT JOIN orders o ON u.user_id=o.user_id AND o.payment_status='Paid'
        GROUP BY u.city ORDER BY "Revenue (₹)" DESC
    """,
    "Funnel Analysis": """
        SELECT event_name AS "Stage", COUNT(*) AS "Events", COUNT(DISTINCT user_id) AS "Users"
        FROM events
        WHERE event_name IN ('Login','Search','View Product','Add To Cart','Checkout','Purchase')
        GROUP BY event_name
        ORDER BY CASE event_name
            WHEN 'Login' THEN 1 WHEN 'Search' THEN 2 WHEN 'View Product' THEN 3
            WHEN 'Add To Cart' THEN 4 WHEN 'Checkout' THEN 5 WHEN 'Purchase' THEN 6 END
    """,
}

selected_query = st.selectbox("Select Query", list(queries.keys()))
df_result = run_query(queries[selected_query])

if not df_result.empty:
    st.dataframe(df_result, use_container_width=True, hide_index=True)

    # Export button
    csv = df_result.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="📥 Export to CSV",
        data=csv,
        file_name=f"{selected_query.lower().replace(' ', '_')}.csv",
        mime="text/csv",
    )
else:
    st.warning("No results returned.")

st.divider()

# ── Custom Query ─────────────────────────────────────────────────────────────
st.subheader("🧪 Run Custom Query")
st.caption("Execute any SELECT query against the analytics database")
custom_sql = st.text_area("SQL Query", value="SELECT COUNT(*) AS total_orders FROM orders WHERE payment_status = 'Paid'", height=100)

if st.button("▶️ Execute", type="primary"):
    if custom_sql.strip().upper().startswith("SELECT"):
        result = run_query(custom_sql)
        if not result.empty:
            st.dataframe(result, use_container_width=True, hide_index=True)
            csv = result.to_csv(index=False).encode("utf-8")
            st.download_button("📥 Export", data=csv, file_name="custom_query.csv", mime="text/csv")
        else:
            st.info("Query returned no results.")
    else:
        st.error("Only SELECT queries are allowed for safety.")
