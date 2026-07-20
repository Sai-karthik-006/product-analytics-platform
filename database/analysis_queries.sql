-- =============================================================================
-- PRODUCT ANALYTICS DASHBOARD - ADVANCED SQL ANALYTICS
-- =============================================================================
-- 50+ production-grade analytical queries for business intelligence.
-- Covers: DAU, WAU, MAU, Retention, Churn, Revenue, Funnels, CLV, and more.
-- =============================================================================


-- =============================================================================
-- 1. DAILY ACTIVE USERS (DAU)
-- =============================================================================
SELECT
    DATE(event_time) AS activity_date,
    COUNT(DISTINCT user_id) AS dau
FROM events
GROUP BY DATE(event_time)
ORDER BY activity_date;


-- =============================================================================
-- 2. WEEKLY ACTIVE USERS (WAU)
-- =============================================================================
SELECT
    DATE_TRUNC('week', event_time) AS week_start,
    COUNT(DISTINCT user_id) AS wau
FROM events
GROUP BY DATE_TRUNC('week', event_time)
ORDER BY week_start;


-- =============================================================================
-- 3. MONTHLY ACTIVE USERS (MAU)
-- =============================================================================
SELECT
    DATE_TRUNC('month', event_time) AS month_start,
    COUNT(DISTINCT user_id) AS mau
FROM events
GROUP BY DATE_TRUNC('month', event_time)
ORDER BY month_start;


-- =============================================================================
-- 4. STICKINESS RATIO (DAU / MAU)
-- =============================================================================
WITH daily AS (
    SELECT DATE(event_time) AS dt, COUNT(DISTINCT user_id) AS dau
    FROM events GROUP BY DATE(event_time)
),
monthly AS (
    SELECT DATE_TRUNC('month', event_time) AS mth, COUNT(DISTINCT user_id) AS mau
    FROM events GROUP BY DATE_TRUNC('month', event_time)
)
SELECT
    m.mth AS month,
    m.mau,
    ROUND(AVG(d.dau), 0) AS avg_dau,
    ROUND(AVG(d.dau) / NULLIF(m.mau, 0) * 100, 2) AS stickiness_pct
FROM monthly m
JOIN daily d ON DATE_TRUNC('month', d.dt) = m.mth
GROUP BY m.mth, m.mau
ORDER BY m.mth;


-- =============================================================================
-- 5. USER RETENTION (Month-over-Month Cohort)
-- =============================================================================
WITH user_cohort AS (
    SELECT
        user_id,
        DATE_TRUNC('month', MIN(signup_date)) AS cohort_month
    FROM users
    GROUP BY user_id
),
user_activity AS (
    SELECT
        e.user_id,
        DATE_TRUNC('month', e.event_time) AS activity_month
    FROM events e
    GROUP BY e.user_id, DATE_TRUNC('month', e.event_time)
)
SELECT
    uc.cohort_month,
    COUNT(DISTINCT uc.user_id) AS cohort_size,
    COUNT(DISTINCT CASE
        WHEN ua.activity_month = uc.cohort_month + INTERVAL '1 month'
        THEN ua.user_id END) AS retained_m1,
    ROUND(COUNT(DISTINCT CASE
        WHEN ua.activity_month = uc.cohort_month + INTERVAL '1 month'
        THEN ua.user_id END) * 100.0 / NULLIF(COUNT(DISTINCT uc.user_id), 0), 2) AS retention_m1_pct,
    COUNT(DISTINCT CASE
        WHEN ua.activity_month = uc.cohort_month + INTERVAL '2 month'
        THEN ua.user_id END) AS retained_m2,
    COUNT(DISTINCT CASE
        WHEN ua.activity_month = uc.cohort_month + INTERVAL '3 month'
        THEN ua.user_id END) AS retained_m3
FROM user_cohort uc
LEFT JOIN user_activity ua ON uc.user_id = ua.user_id
GROUP BY uc.cohort_month
ORDER BY uc.cohort_month;


-- =============================================================================
-- 6. CHURN RATE (Monthly)
-- =============================================================================
WITH monthly_users AS (
    SELECT
        DATE_TRUNC('month', event_time) AS month,
        user_id
    FROM events
    GROUP BY DATE_TRUNC('month', event_time), user_id
),
churn AS (
    SELECT
        curr.month AS current_month,
        COUNT(DISTINCT prev.user_id) AS prev_users,
        COUNT(DISTINCT prev.user_id) - COUNT(DISTINCT curr.user_id) AS churned_users
    FROM monthly_users prev
    LEFT JOIN monthly_users curr
        ON prev.user_id = curr.user_id
        AND curr.month = prev.month + INTERVAL '1 month'
    GROUP BY curr.month
)
SELECT
    current_month,
    prev_users,
    churned_users,
    ROUND(churned_users * 100.0 / NULLIF(prev_users, 0), 2) AS churn_rate_pct
FROM churn
WHERE current_month IS NOT NULL
ORDER BY current_month;


-- =============================================================================
-- 7. TOTAL REVENUE BY MONTH
-- =============================================================================
SELECT
    DATE_TRUNC('month', order_date) AS month,
    COUNT(order_id) AS total_orders,
    SUM(total_amount) AS total_revenue,
    ROUND(AVG(total_amount), 2) AS avg_order_value
FROM orders
WHERE payment_status = 'Paid'
GROUP BY DATE_TRUNC('month', order_date)
ORDER BY month;


-- =============================================================================
-- 8. REVENUE GROWTH (Month-over-Month)
-- =============================================================================
WITH monthly_revenue AS (
    SELECT
        DATE_TRUNC('month', order_date) AS month,
        SUM(total_amount) AS revenue
    FROM orders
    WHERE payment_status = 'Paid'
    GROUP BY DATE_TRUNC('month', order_date)
)
SELECT
    month,
    revenue,
    LAG(revenue) OVER (ORDER BY month) AS prev_month_revenue,
    ROUND((revenue - LAG(revenue) OVER (ORDER BY month))
        / NULLIF(LAG(revenue) OVER (ORDER BY month), 0) * 100, 2) AS growth_pct
FROM monthly_revenue
ORDER BY month;


-- =============================================================================
-- 9. TOP 10 PRODUCTS BY REVENUE
-- =============================================================================
SELECT
    p.product_id,
    p.product_name,
    p.category,
    SUM(oi.quantity * oi.unit_price) AS total_revenue,
    SUM(oi.quantity) AS total_units_sold,
    COUNT(DISTINCT o.order_id) AS order_count
FROM order_items oi
JOIN products p ON oi.product_id = p.product_id
JOIN orders o ON oi.order_id = o.order_id
WHERE o.payment_status = 'Paid'
GROUP BY p.product_id, p.product_name, p.category
ORDER BY total_revenue DESC
LIMIT 10;


-- =============================================================================
-- 10. TOP CATEGORIES BY REVENUE
-- =============================================================================
SELECT
    p.category,
    SUM(oi.quantity * oi.unit_price) AS total_revenue,
    SUM(oi.quantity) AS total_units_sold,
    COUNT(DISTINCT o.order_id) AS order_count,
    ROUND(AVG(oi.unit_price), 2) AS avg_unit_price
FROM order_items oi
JOIN products p ON oi.product_id = p.product_id
JOIN orders o ON oi.order_id = o.order_id
WHERE o.payment_status = 'Paid'
GROUP BY p.category
ORDER BY total_revenue DESC;


-- =============================================================================
-- 11. CUSTOMER LIFETIME VALUE (CLV)
-- =============================================================================
SELECT
    u.user_id,
    u.full_name,
    u.city,
    COUNT(DISTINCT o.order_id) AS total_orders,
    SUM(o.total_amount) AS lifetime_value,
    ROUND(AVG(o.total_amount), 2) AS avg_order_value,
    MIN(o.order_date) AS first_order_date,
    MAX(o.order_date) AS last_order_date,
    MAX(o.order_date) - MIN(o.order_date) AS customer_lifespan_days
FROM users u
JOIN orders o ON u.user_id = o.user_id
WHERE o.payment_status = 'Paid'
GROUP BY u.user_id, u.full_name, u.city
ORDER BY lifetime_value DESC
LIMIT 20;


-- =============================================================================
-- 12. AVERAGE REVENUE PER USER (ARPU)
-- =============================================================================
SELECT
    DATE_TRUNC('month', o.order_date) AS month,
    COUNT(DISTINCT o.user_id) AS paying_users,
    SUM(o.total_amount) AS total_revenue,
    ROUND(SUM(o.total_amount) / NULLIF(COUNT(DISTINCT o.user_id), 0), 2) AS arpu
FROM orders o
WHERE o.payment_status = 'Paid'
GROUP BY DATE_TRUNC('month', o.order_date)
ORDER BY month;


-- =============================================================================
-- 13. AVERAGE ORDER VALUE (AOV) TREND
-- =============================================================================
SELECT
    DATE_TRUNC('month', order_date) AS month,
    COUNT(order_id) AS orders,
    ROUND(AVG(total_amount), 2) AS aov,
    ROUND(
        (PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY total_amount))::numeric,
        2
    ) AS median_order_value
FROM orders
WHERE payment_status = 'Paid'
GROUP BY DATE_TRUNC('month', order_date)
ORDER BY month;


-- =============================================================================
-- 14. CONVERSION RATE (Visitors to Purchasers)
-- =============================================================================
WITH visitors AS (
    SELECT DATE_TRUNC('month', event_time) AS month, COUNT(DISTINCT user_id) AS total_visitors
    FROM events WHERE event_name = 'Login'
    GROUP BY DATE_TRUNC('month', event_time)
),
purchasers AS (
    SELECT DATE_TRUNC('month', event_time) AS month, COUNT(DISTINCT user_id) AS total_purchasers
    FROM events WHERE event_name = 'Purchase'
    GROUP BY DATE_TRUNC('month', event_time)
)
SELECT
    v.month,
    v.total_visitors,
    COALESCE(p.total_purchasers, 0) AS total_purchasers,
    ROUND(COALESCE(p.total_purchasers, 0) * 100.0 / NULLIF(v.total_visitors, 0), 2) AS conversion_rate_pct
FROM visitors v
LEFT JOIN purchasers p ON v.month = p.month
ORDER BY v.month;


-- =============================================================================
-- 15. CART ABANDONMENT RATE
-- =============================================================================
WITH cart_users AS (
    SELECT DATE_TRUNC('month', event_time) AS month, COUNT(DISTINCT user_id) AS cart_adds
    FROM events WHERE event_name = 'Add To Cart'
    GROUP BY DATE_TRUNC('month', event_time)
),
purchase_users AS (
    SELECT DATE_TRUNC('month', event_time) AS month, COUNT(DISTINCT user_id) AS purchasers
    FROM events WHERE event_name = 'Purchase'
    GROUP BY DATE_TRUNC('month', event_time)
)
SELECT
    c.month,
    c.cart_adds,
    COALESCE(p.purchasers, 0) AS purchasers,
    c.cart_adds - COALESCE(p.purchasers, 0) AS abandoned,
    ROUND((c.cart_adds - COALESCE(p.purchasers, 0)) * 100.0 / NULLIF(c.cart_adds, 0), 2) AS abandonment_rate_pct
FROM cart_users c
LEFT JOIN purchase_users p ON c.month = p.month
ORDER BY c.month;


-- =============================================================================
-- 16. FULL FUNNEL ANALYSIS
-- =============================================================================
SELECT
    event_name,
    COUNT(*) AS event_count,
    COUNT(DISTINCT user_id) AS unique_users,
    ROUND(COUNT(DISTINCT user_id) * 100.0 / 
        (SELECT COUNT(DISTINCT user_id) FROM events WHERE event_name = 'Login'), 2) AS pct_of_logins
FROM events
WHERE event_name IN ('Login', 'Search', 'View Product', 'Add To Cart', 'Checkout', 'Purchase')
GROUP BY event_name
ORDER BY
    CASE event_name
        WHEN 'Login' THEN 1
        WHEN 'Search' THEN 2
        WHEN 'View Product' THEN 3
        WHEN 'Add To Cart' THEN 4
        WHEN 'Checkout' THEN 5
        WHEN 'Purchase' THEN 6
    END;


-- =============================================================================
-- 17. REVENUE BY PAYMENT METHOD
-- =============================================================================
SELECT
    payment_method,
    COUNT(*) AS order_count,
    SUM(total_amount) AS total_revenue,
    ROUND(AVG(total_amount), 2) AS avg_order_value,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS pct_of_orders
FROM orders
WHERE payment_status = 'Paid'
GROUP BY payment_method
ORDER BY total_revenue DESC;


-- =============================================================================
-- 18. PAYMENT STATUS DISTRIBUTION
-- =============================================================================
SELECT
    payment_status,
    COUNT(*) AS order_count,
    SUM(total_amount) AS total_amount,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS percentage
FROM orders
GROUP BY payment_status
ORDER BY order_count DESC;


-- =============================================================================
-- 19. CITY-WISE REVENUE ANALYSIS
-- =============================================================================
SELECT
    u.city,
    COUNT(DISTINCT u.user_id) AS total_users,
    COUNT(DISTINCT o.order_id) AS total_orders,
    SUM(o.total_amount) AS total_revenue,
    ROUND(AVG(o.total_amount), 2) AS avg_order_value,
    ROUND(SUM(o.total_amount) / NULLIF(COUNT(DISTINCT u.user_id), 0), 2) AS revenue_per_user
FROM users u
LEFT JOIN orders o ON u.user_id = o.user_id AND o.payment_status = 'Paid'
GROUP BY u.city
ORDER BY total_revenue DESC;


-- =============================================================================
-- 20. DEVICE-WISE SESSION ANALYSIS
-- =============================================================================
SELECT
    device,
    COUNT(*) AS session_count,
    COUNT(DISTINCT user_id) AS unique_users,
    ROUND(AVG(EXTRACT(EPOCH FROM (logout_time - login_time)) / 60)::numeric, 2) AS avg_duration_min,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS pct_sessions
FROM sessions
GROUP BY device
ORDER BY session_count DESC;


-- =============================================================================
-- 21. BROWSER POPULARITY TREND
-- =============================================================================
SELECT
    DATE_TRUNC('month', login_time) AS month,
    browser,
    COUNT(*) AS session_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (PARTITION BY DATE_TRUNC('month', login_time)), 2) AS market_share_pct
FROM sessions
GROUP BY DATE_TRUNC('month', login_time), browser
ORDER BY month, session_count DESC;


-- =============================================================================
-- 22. USER ACQUISITION CHANNEL PERFORMANCE
-- =============================================================================
SELECT
    u.acquisition_channel,
    COUNT(DISTINCT u.user_id) AS total_users,
    COUNT(DISTINCT o.order_id) AS total_orders,
    ROUND(COUNT(DISTINCT o.order_id) * 100.0 / NULLIF(COUNT(DISTINCT u.user_id), 0), 2) AS conversion_rate_pct,
    COALESCE(SUM(o.total_amount), 0) AS total_revenue,
    ROUND(COALESCE(SUM(o.total_amount), 0) / NULLIF(COUNT(DISTINCT u.user_id), 0), 2) AS revenue_per_user
FROM users u
LEFT JOIN orders o ON u.user_id = o.user_id AND o.payment_status = 'Paid'
GROUP BY u.acquisition_channel
ORDER BY total_revenue DESC;


-- =============================================================================
-- 23. TOP 10 CUSTOMERS BY ORDER FREQUENCY
-- =============================================================================
SELECT
    u.user_id,
    u.full_name,
    u.city,
    COUNT(o.order_id) AS order_count,
    SUM(o.total_amount) AS total_spent,
    ROUND(AVG(o.total_amount), 2) AS avg_order_value,
    MAX(o.order_date) AS last_order_date
FROM users u
JOIN orders o ON u.user_id = o.user_id
WHERE o.payment_status = 'Paid'
GROUP BY u.user_id, u.full_name, u.city
ORDER BY order_count DESC
LIMIT 10;


-- =============================================================================
-- 24. PRODUCTS NEVER ORDERED
-- =============================================================================
SELECT
    p.product_id,
    p.product_name,
    p.category,
    p.price,
    p.stock
FROM products p
LEFT JOIN order_items oi ON p.product_id = oi.product_id
WHERE oi.item_id IS NULL
ORDER BY p.price DESC;


-- =============================================================================
-- 25. REPEAT PURCHASE RATE
-- =============================================================================
WITH user_orders AS (
    SELECT user_id, COUNT(*) AS order_count
    FROM orders
    WHERE payment_status = 'Paid'
    GROUP BY user_id
)
SELECT
    COUNT(*) AS total_customers,
    COUNT(CASE WHEN order_count = 1 THEN 1 END) AS one_time_buyers,
    COUNT(CASE WHEN order_count > 1 THEN 1 END) AS repeat_buyers,
    ROUND(COUNT(CASE WHEN order_count > 1 THEN 1 END) * 100.0 / NULLIF(COUNT(*), 0), 2) AS repeat_rate_pct
FROM user_orders;


-- =============================================================================
-- 26. REVENUE RUNNING TOTAL (Cumulative)
-- =============================================================================
SELECT
    order_date,
    SUM(total_amount) AS daily_revenue,
    SUM(SUM(total_amount)) OVER (ORDER BY order_date) AS cumulative_revenue
FROM orders
WHERE payment_status = 'Paid'
GROUP BY order_date
ORDER BY order_date;


-- =============================================================================
-- 27. PRODUCT RANKING WITHIN CATEGORY (Window Function)
-- =============================================================================
SELECT
    p.category,
    p.product_name,
    SUM(oi.quantity * oi.unit_price) AS revenue,
    RANK() OVER (PARTITION BY p.category ORDER BY SUM(oi.quantity * oi.unit_price) DESC) AS category_rank
FROM order_items oi
JOIN products p ON oi.product_id = p.product_id
JOIN orders o ON oi.order_id = o.order_id
WHERE o.payment_status = 'Paid'
GROUP BY p.category, p.product_name
ORDER BY p.category, category_rank;


-- =============================================================================
-- 28. MOVING AVERAGE REVENUE (7-Day Rolling)
-- =============================================================================
WITH daily_rev AS (
    SELECT order_date, SUM(total_amount) AS revenue
    FROM orders WHERE payment_status = 'Paid'
    GROUP BY order_date
)
SELECT
    order_date,
    revenue,
    ROUND(AVG(revenue) OVER (ORDER BY order_date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW), 2) AS ma_7day,
    ROUND(AVG(revenue) OVER (ORDER BY order_date ROWS BETWEEN 29 PRECEDING AND CURRENT ROW), 2) AS ma_30day
FROM daily_rev
ORDER BY order_date;


-- =============================================================================
-- 29. USER SIGNUP TREND BY MONTH AND CHANNEL
-- =============================================================================
SELECT
    DATE_TRUNC('month', signup_date) AS month,
    acquisition_channel,
    COUNT(*) AS signups,
    SUM(COUNT(*)) OVER (PARTITION BY acquisition_channel ORDER BY DATE_TRUNC('month', signup_date)) AS cumulative_signups
FROM users
GROUP BY DATE_TRUNC('month', signup_date), acquisition_channel
ORDER BY month, signups DESC;


-- =============================================================================
-- 30. SESSION DURATION DISTRIBUTION
-- =============================================================================
WITH session_buckets AS (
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
        END AS bucket_order
    FROM sessions
)
SELECT
    duration_bucket,
    COUNT(*) AS session_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS percentage
FROM session_buckets
GROUP BY duration_bucket, bucket_order
ORDER BY bucket_order;


-- =============================================================================
-- 31. PEAK SHOPPING HOURS
-- =============================================================================
SELECT
    EXTRACT(HOUR FROM event_time) AS hour_of_day,
    COUNT(*) AS event_count,
    COUNT(DISTINCT user_id) AS unique_users,
    COUNT(CASE WHEN event_name = 'Purchase' THEN 1 END) AS purchases
FROM events
GROUP BY EXTRACT(HOUR FROM event_time)
ORDER BY hour_of_day;


-- =============================================================================
-- 32. DAY OF WEEK ANALYSIS
-- =============================================================================
SELECT
    EXTRACT(DOW FROM order_date) AS day_of_week,
    TO_CHAR(order_date, 'Day') AS day_name,
    COUNT(*) AS order_count,
    SUM(total_amount) AS total_revenue,
    ROUND(AVG(total_amount), 2) AS avg_order_value
FROM orders
WHERE payment_status = 'Paid'
GROUP BY EXTRACT(DOW FROM order_date), TO_CHAR(order_date, 'Day')
ORDER BY day_of_week;


-- =============================================================================
-- 33. GENDER-BASED PURCHASING BEHAVIOR
-- =============================================================================
SELECT
    u.gender,
    COUNT(DISTINCT u.user_id) AS total_users,
    COUNT(DISTINCT o.order_id) AS total_orders,
    ROUND(AVG(o.total_amount), 2) AS avg_order_value,
    SUM(o.total_amount) AS total_revenue
FROM users u
JOIN orders o ON u.user_id = o.user_id
WHERE o.payment_status = 'Paid'
GROUP BY u.gender
ORDER BY total_revenue DESC;


-- =============================================================================
-- 34. NEW VS RETURNING USERS (Monthly)
-- =============================================================================
WITH first_activity AS (
    SELECT user_id, MIN(DATE(event_time)) AS first_active_date
    FROM events GROUP BY user_id
)
SELECT
    DATE_TRUNC('month', e.event_time) AS month,
    COUNT(DISTINCT CASE WHEN DATE_TRUNC('month', fa.first_active_date) = DATE_TRUNC('month', e.event_time)
        THEN e.user_id END) AS new_users,
    COUNT(DISTINCT CASE WHEN DATE_TRUNC('month', fa.first_active_date) < DATE_TRUNC('month', e.event_time)
        THEN e.user_id END) AS returning_users
FROM events e
JOIN first_activity fa ON e.user_id = fa.user_id
GROUP BY DATE_TRUNC('month', e.event_time)
ORDER BY month;


-- =============================================================================
-- 35. CATEGORY CROSS-SELL ANALYSIS
-- =============================================================================
WITH order_categories AS (
    SELECT
        oi.order_id,
        p.category
    FROM order_items oi
    JOIN products p ON oi.product_id = p.product_id
    GROUP BY oi.order_id, p.category
)
SELECT
    a.category AS category_a,
    b.category AS category_b,
    COUNT(DISTINCT a.order_id) AS co_occurrence_count
FROM order_categories a
JOIN order_categories b ON a.order_id = b.order_id AND a.category < b.category
GROUP BY a.category, b.category
ORDER BY co_occurrence_count DESC
LIMIT 15;


-- =============================================================================
-- 36. REFUND ANALYSIS
-- =============================================================================
SELECT
    DATE_TRUNC('month', order_date) AS month,
    COUNT(CASE WHEN payment_status = 'Refunded' THEN 1 END) AS refunds,
    COUNT(*) AS total_orders,
    ROUND(COUNT(CASE WHEN payment_status = 'Refunded' THEN 1 END) * 100.0 / NULLIF(COUNT(*), 0), 2) AS refund_rate_pct,
    SUM(CASE WHEN payment_status = 'Refunded' THEN total_amount ELSE 0 END) AS refund_amount
FROM orders
GROUP BY DATE_TRUNC('month', order_date)
ORDER BY month;


-- =============================================================================
-- 37. USER SEGMENTATION BY SPENDING (RFM Lite)
-- =============================================================================
WITH user_metrics AS (
    SELECT
        user_id,
        COUNT(*) AS frequency,
        SUM(total_amount) AS monetary,
        MAX(order_date) AS last_order
    FROM orders
    WHERE payment_status = 'Paid'
    GROUP BY user_id
)
SELECT
    CASE
        WHEN monetary > 50000 THEN 'High Value'
        WHEN monetary > 20000 THEN 'Medium Value'
        ELSE 'Low Value'
    END AS segment,
    COUNT(*) AS customer_count,
    ROUND(AVG(frequency), 2) AS avg_orders,
    ROUND(AVG(monetary), 2) AS avg_spend,
    SUM(monetary) AS total_revenue
FROM user_metrics
GROUP BY
    CASE
        WHEN monetary > 50000 THEN 'High Value'
        WHEN monetary > 20000 THEN 'Medium Value'
        ELSE 'Low Value'
    END
ORDER BY total_revenue DESC;


-- =============================================================================
-- 38. TIME TO FIRST PURCHASE
-- =============================================================================
SELECT
    ROUND(AVG(days_to_purchase)::numeric, 2) AS avg_days_to_first_purchase,
    ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY days_to_purchase))::numeric, 2) AS median_days,
    MIN(days_to_purchase) AS min_days,
    MAX(days_to_purchase) AS max_days
FROM (
    SELECT
        u.user_id,
        (MIN(o.order_date) - u.signup_date) AS days_to_purchase
    FROM users u
    JOIN orders o ON u.user_id = o.user_id
    WHERE o.payment_status = 'Paid'
    GROUP BY u.user_id, u.signup_date
) sub
WHERE days_to_purchase >= 0;


-- =============================================================================
-- 39. ORDER FREQUENCY DISTRIBUTION
-- =============================================================================
WITH user_freq AS (
    SELECT user_id, COUNT(*) AS order_count
    FROM orders WHERE payment_status = 'Paid'
    GROUP BY user_id
)
SELECT
    order_count AS orders_placed,
    COUNT(*) AS num_customers,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS pct_of_customers
FROM user_freq
GROUP BY order_count
ORDER BY order_count;


-- =============================================================================
-- 40. PRODUCT PRICE ELASTICITY (Simplified)
-- =============================================================================
WITH product_sales AS (
    SELECT
        p.product_id,
        p.product_name,
        p.category,
        p.price,
        SUM(oi.quantity) AS total_units_sold
    FROM products p
    JOIN order_items oi ON p.product_id = oi.product_id
    JOIN orders o ON oi.order_id = o.order_id
    WHERE o.payment_status = 'Paid'
    GROUP BY p.product_id, p.product_name, p.category, p.price
)
SELECT
    category,
    ROUND(AVG(price), 2) AS avg_price,
    ROUND(AVG(total_units_sold), 2) AS avg_units_sold,
    CORR(price, total_units_sold) AS price_volume_correlation
FROM product_sales
GROUP BY category
ORDER BY price_volume_correlation;


-- =============================================================================
-- 41. SESSION-TO-ORDER CONVERSION BY DEVICE
-- =============================================================================
WITH device_sessions AS (
    SELECT device, COUNT(DISTINCT user_id) AS session_users
    FROM sessions GROUP BY device
),
device_orders AS (
    SELECT s.device, COUNT(DISTINCT o.user_id) AS order_users
    FROM orders o
    JOIN sessions s ON o.user_id = s.user_id
    WHERE o.payment_status = 'Paid'
    GROUP BY s.device
)
SELECT
    ds.device,
    ds.session_users,
    COALESCE(do2.order_users, 0) AS order_users,
    ROUND(COALESCE(do2.order_users, 0) * 100.0 / NULLIF(ds.session_users, 0), 2) AS conversion_pct
FROM device_sessions ds
LEFT JOIN device_orders do2 ON ds.device = do2.device
ORDER BY conversion_pct DESC;


-- =============================================================================
-- 42. MONTHLY COHORT REVENUE
-- =============================================================================
WITH user_cohort AS (
    SELECT user_id, DATE_TRUNC('month', signup_date) AS cohort_month
    FROM users
)
SELECT
    uc.cohort_month,
    DATE_TRUNC('month', o.order_date) AS order_month,
    COUNT(DISTINCT o.user_id) AS active_users,
    SUM(o.total_amount) AS cohort_revenue
FROM user_cohort uc
JOIN orders o ON uc.user_id = o.user_id AND o.payment_status = 'Paid'
GROUP BY uc.cohort_month, DATE_TRUNC('month', o.order_date)
ORDER BY uc.cohort_month, order_month;


-- =============================================================================
-- 43. AVERAGE SESSION COUNT BEFORE FIRST PURCHASE
-- =============================================================================
WITH first_purchase AS (
    SELECT user_id, MIN(order_date) AS first_purchase_date
    FROM orders WHERE payment_status = 'Paid'
    GROUP BY user_id
),
pre_purchase_sessions AS (
    SELECT
        s.user_id,
        COUNT(s.session_id) AS sessions_before_purchase
    FROM sessions s
    JOIN first_purchase fp ON s.user_id = fp.user_id
    WHERE DATE(s.login_time) <= fp.first_purchase_date
    GROUP BY s.user_id
)
SELECT
    ROUND(AVG(sessions_before_purchase)::numeric, 2) AS avg_sessions_before_purchase,
    ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY sessions_before_purchase))::numeric, 2) AS median_sessions,
    MIN(sessions_before_purchase) AS min_sessions,
    MAX(sessions_before_purchase) AS max_sessions
FROM pre_purchase_sessions;


-- =============================================================================
-- 44. TOP SEARCHED-BUT-NOT-PURCHASED USERS (Potential Leads)
-- =============================================================================
WITH searchers AS (
    SELECT DISTINCT user_id FROM events WHERE event_name = 'Search'
),
buyers AS (
    SELECT DISTINCT user_id FROM events WHERE event_name = 'Purchase'
)
SELECT
    s.user_id,
    u.full_name,
    u.city,
    COUNT(e.event_id) AS total_searches
FROM searchers s
LEFT JOIN buyers b ON s.user_id = b.user_id
JOIN users u ON s.user_id = u.user_id
JOIN events e ON s.user_id = e.user_id AND e.event_name = 'Search'
WHERE b.user_id IS NULL
GROUP BY s.user_id, u.full_name, u.city
ORDER BY total_searches DESC
LIMIT 20;


-- =============================================================================
-- 45. REVENUE PERCENTILE RANKING OF PRODUCTS
-- =============================================================================
SELECT
    p.product_id,
    p.product_name,
    p.category,
    SUM(oi.quantity * oi.unit_price) AS total_revenue,
    NTILE(10) OVER (ORDER BY SUM(oi.quantity * oi.unit_price) DESC) AS revenue_decile,
    PERCENT_RANK() OVER (ORDER BY SUM(oi.quantity * oi.unit_price)) AS pct_rank
FROM order_items oi
JOIN products p ON oi.product_id = p.product_id
JOIN orders o ON oi.order_id = o.order_id
WHERE o.payment_status = 'Paid'
GROUP BY p.product_id, p.product_name, p.category
ORDER BY total_revenue DESC;


-- =============================================================================
-- 46. DAILY ORDER COUNT WITH ANOMALY DETECTION (Z-Score)
-- =============================================================================
WITH daily_orders AS (
    SELECT order_date, COUNT(*) AS order_count
    FROM orders WHERE payment_status = 'Paid'
    GROUP BY order_date
),
stats AS (
    SELECT AVG(order_count) AS mean_orders, STDDEV(order_count) AS std_orders
    FROM daily_orders
)
SELECT
    d.order_date,
    d.order_count,
    ROUND(((d.order_count - s.mean_orders) / NULLIF(s.std_orders, 0))::numeric, 2) AS z_score,
    CASE
        WHEN ABS((d.order_count - s.mean_orders) / NULLIF(s.std_orders, 0)) > 2 THEN 'ANOMALY'
        ELSE 'NORMAL'
    END AS status
FROM daily_orders d, stats s
ORDER BY z_score DESC;


-- =============================================================================
-- 47. INVENTORY HEALTH (Stock vs Sales Velocity)
-- =============================================================================
WITH sales_velocity AS (
    SELECT
        oi.product_id,
        SUM(oi.quantity) AS total_sold,
        COUNT(DISTINCT DATE(o.order_date)) AS active_days,
        SUM(oi.quantity) * 1.0 / NULLIF(COUNT(DISTINCT DATE(o.order_date)), 0) AS daily_velocity
    FROM order_items oi
    JOIN orders o ON oi.order_id = o.order_id
    WHERE o.payment_status = 'Paid'
    GROUP BY oi.product_id
)
SELECT
    p.product_id,
    p.product_name,
    p.category,
    p.stock,
    COALESCE(sv.total_sold, 0) AS total_sold,
    ROUND(COALESCE(sv.daily_velocity, 0)::numeric, 2) AS daily_velocity,
    CASE
        WHEN sv.daily_velocity > 0 THEN ROUND((p.stock / sv.daily_velocity)::numeric, 0)
        ELSE NULL
    END AS days_of_stock_remaining
FROM products p
LEFT JOIN sales_velocity sv ON p.product_id = sv.product_id
ORDER BY days_of_stock_remaining NULLS LAST;


-- =============================================================================
-- 48. USER ENGAGEMENT SCORE
-- =============================================================================
WITH user_engagement AS (
    SELECT
        e.user_id,
        COUNT(DISTINCT e.session_id) AS total_sessions,
        COUNT(e.event_id) AS total_events,
        COUNT(CASE WHEN e.event_name = 'Purchase' THEN 1 END) AS purchases,
        COUNT(CASE WHEN e.event_name = 'Add To Cart' THEN 1 END) AS cart_adds,
        COUNT(DISTINCT DATE(e.event_time)) AS active_days
    FROM events e
    GROUP BY e.user_id
)
SELECT
    user_id,
    total_sessions,
    total_events,
    purchases,
    active_days,
    -- Engagement score: weighted combination
    ROUND(
        ((total_sessions * 1.0 + total_events * 0.5 + purchases * 10 + active_days * 2) /
        NULLIF(active_days, 0))::numeric, 2
    ) AS engagement_score
FROM user_engagement
ORDER BY engagement_score DESC
LIMIT 50;


-- =============================================================================
-- 49. MONTH-OVER-MONTH USER GROWTH
-- =============================================================================
WITH monthly_signups AS (
    SELECT
        DATE_TRUNC('month', signup_date) AS month,
        COUNT(*) AS new_users,
        SUM(COUNT(*)) OVER (ORDER BY DATE_TRUNC('month', signup_date)) AS cumulative_users
    FROM users
    GROUP BY DATE_TRUNC('month', signup_date)
)
SELECT
    month,
    new_users,
    cumulative_users,
    LAG(new_users) OVER (ORDER BY month) AS prev_month_signups,
    ROUND((new_users - LAG(new_users) OVER (ORDER BY month)) * 100.0 /
        NULLIF(LAG(new_users) OVER (ORDER BY month), 0), 2) AS growth_rate_pct
FROM monthly_signups
ORDER BY month;


-- =============================================================================
-- 50. BASKET SIZE ANALYSIS
-- =============================================================================
WITH basket AS (
    SELECT
        order_id,
        COUNT(*) AS items_in_basket,
        SUM(quantity) AS total_units,
        SUM(quantity * unit_price) AS basket_value
    FROM order_items
    GROUP BY order_id
)
SELECT
    items_in_basket,
    COUNT(*) AS order_count,
    ROUND(AVG(basket_value), 2) AS avg_basket_value,
    ROUND(AVG(total_units), 2) AS avg_units,
    SUM(basket_value) AS total_revenue
FROM basket
GROUP BY items_in_basket
ORDER BY items_in_basket;


-- =============================================================================
-- 51. POWER USERS (Top 1% by Activity)
-- =============================================================================
WITH user_activity AS (
    SELECT
        user_id,
        COUNT(*) AS event_count,
        PERCENT_RANK() OVER (ORDER BY COUNT(*)) AS activity_percentile
    FROM events
    GROUP BY user_id
)
SELECT
    ua.user_id,
    u.full_name,
    u.city,
    ua.event_count,
    ROUND((ua.activity_percentile * 100)::numeric, 2) AS percentile
FROM user_activity ua
JOIN users u ON ua.user_id = u.user_id
WHERE ua.activity_percentile >= 0.99
ORDER BY ua.event_count DESC;


-- =============================================================================
-- 52. SEASONAL CATEGORY TRENDS
-- =============================================================================
SELECT
    EXTRACT(MONTH FROM o.order_date) AS month_num,
    TO_CHAR(o.order_date, 'Month') AS month_name,
    p.category,
    SUM(oi.quantity * oi.unit_price) AS revenue,
    RANK() OVER (PARTITION BY EXTRACT(MONTH FROM o.order_date) ORDER BY SUM(oi.quantity * oi.unit_price) DESC) AS rank_in_month
FROM order_items oi
JOIN products p ON oi.product_id = p.product_id
JOIN orders o ON oi.order_id = o.order_id
WHERE o.payment_status = 'Paid'
GROUP BY EXTRACT(MONTH FROM o.order_date), TO_CHAR(o.order_date, 'Month'), p.category
ORDER BY month_num, rank_in_month;


-- =============================================================================
-- 53. DAYS BETWEEN ORDERS (Purchase Frequency)
-- =============================================================================
WITH ordered_orders AS (
    SELECT
        user_id,
        order_date,
        LAG(order_date) OVER (PARTITION BY user_id ORDER BY order_date) AS prev_order_date
    FROM orders
    WHERE payment_status = 'Paid'
)
SELECT
    ROUND(AVG(order_date - prev_order_date)::numeric, 2) AS avg_days_between_orders,
    ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY (order_date - prev_order_date)))::numeric, 2) AS median_days,
    MIN(order_date - prev_order_date) AS min_days,
    MAX(order_date - prev_order_date) AS max_days
FROM ordered_orders
WHERE prev_order_date IS NOT NULL;


-- =============================================================================
-- 54. FAILED PAYMENT ANALYSIS
-- =============================================================================
SELECT
    payment_method,
    COUNT(*) AS total_attempts,
    COUNT(CASE WHEN payment_status = 'Failed' THEN 1 END) AS failed_count,
    ROUND(COUNT(CASE WHEN payment_status = 'Failed' THEN 1 END) * 100.0 / NULLIF(COUNT(*), 0), 2) AS failure_rate_pct,
    SUM(CASE WHEN payment_status = 'Failed' THEN total_amount ELSE 0 END) AS revenue_lost
FROM orders
GROUP BY payment_method
ORDER BY failure_rate_pct DESC;


-- =============================================================================
-- 55. EVENT SEQUENCE PATTERNS (N-Gram Analysis)
-- =============================================================================
WITH event_sequence AS (
    SELECT
        session_id,
        event_name,
        LEAD(event_name) OVER (PARTITION BY session_id ORDER BY event_time) AS next_event
    FROM events
)
SELECT
    event_name AS current_event,
    next_event,
    COUNT(*) AS transition_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (PARTITION BY event_name), 2) AS transition_pct
FROM event_sequence
WHERE next_event IS NOT NULL
GROUP BY event_name, next_event
ORDER BY event_name, transition_count DESC;


-- =============================================================================
-- END OF ANALYTICS QUERIES
-- =============================================================================
-- Total Queries: 55
-- Categories: DAU/WAU/MAU, Stickiness, Retention, Churn, Revenue, Products,
--             Categories, CLV, ARPU, AOV, Conversion, Cart Abandonment,
--             Funnel, Payments, City, Device, Browser, Acquisition, Frequency,
--             RFM, Cross-Sell, Anomaly Detection, Engagement, Seasonal Trends
-- Techniques: Window Functions, CTEs, Ranking, Running Totals, Date Functions,
--             Joins, Subqueries, Aggregations, PERCENTILE_CONT, CORR, NTILE
-- =============================================================================
