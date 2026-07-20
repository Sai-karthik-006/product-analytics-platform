-- =============================================================================
-- PRODUCT ANALYTICS DASHBOARD - DATABASE SCHEMA
-- =============================================================================
-- PostgreSQL Production Schema
-- Version: 1.0.0
-- Description: Complete schema for product analytics with proper constraints,
--              indexes, and referential integrity.
-- =============================================================================

-- Drop existing tables (in dependency order)
DROP TABLE IF EXISTS events CASCADE;
DROP TABLE IF EXISTS order_items CASCADE;
DROP TABLE IF EXISTS orders CASCADE;
DROP TABLE IF EXISTS sessions CASCADE;
DROP TABLE IF EXISTS products CASCADE;
DROP TABLE IF EXISTS users CASCADE;


-- =============================================================================
-- TABLE: users
-- =============================================================================
-- Stores registered user information with Indian demographics.
-- =============================================================================

CREATE TABLE users (
    user_id         VARCHAR(10)     PRIMARY KEY,
    full_name       VARCHAR(100)    NOT NULL,
    email           VARCHAR(150)    NOT NULL UNIQUE,
    gender          VARCHAR(15)     NOT NULL,
    city            VARCHAR(50)     NOT NULL,
    signup_date     DATE            NOT NULL,
    acquisition_channel VARCHAR(20) NOT NULL,

    -- Constraints
    CONSTRAINT chk_users_gender
        CHECK (gender IN ('Male', 'Female', 'Non-Binary')),
    CONSTRAINT chk_users_city
        CHECK (city IN ('Hyderabad', 'Bangalore', 'Chennai', 'Mumbai', 'Delhi',
                        'Pune', 'Visakhapatnam', 'Vijayawada', 'Kolkata', 'Ahmedabad')),
    CONSTRAINT chk_users_channel
        CHECK (acquisition_channel IN ('Google', 'Facebook', 'Instagram',
                                        'LinkedIn', 'Referral', 'Organic')),
    CONSTRAINT chk_users_email_format
        CHECK (email ~* '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$')
);

-- Indexes for users
CREATE INDEX idx_users_city ON users(city);
CREATE INDEX idx_users_signup_date ON users(signup_date);
CREATE INDEX idx_users_acquisition_channel ON users(acquisition_channel);
CREATE INDEX idx_users_gender ON users(gender);
CREATE INDEX idx_users_email ON users(email);

COMMENT ON TABLE users IS 'Registered platform users with Indian demographics';
COMMENT ON COLUMN users.user_id IS 'Unique user identifier (format: USRxxxxx)';
COMMENT ON COLUMN users.acquisition_channel IS 'Marketing channel through which user was acquired';


-- =============================================================================
-- TABLE: products
-- =============================================================================
-- Product catalog with categories and Indian market pricing.
-- =============================================================================

CREATE TABLE products (
    product_id      VARCHAR(10)     PRIMARY KEY,
    product_name    VARCHAR(200)    NOT NULL,
    category        VARCHAR(30)     NOT NULL,
    price           NUMERIC(10, 2)  NOT NULL,
    stock           INTEGER         NOT NULL,

    -- Constraints
    CONSTRAINT chk_products_category
        CHECK (category IN ('Electronics', 'Fashion', 'Books', 'Home', 'Kitchen',
                            'Beauty', 'Sports', 'Furniture', 'Accessories', 'Groceries')),
    CONSTRAINT chk_products_price_positive
        CHECK (price >= 99.00 AND price <= 50000.00),
    CONSTRAINT chk_products_stock_non_negative
        CHECK (stock >= 0)
);

-- Indexes for products
CREATE INDEX idx_products_category ON products(category);
CREATE INDEX idx_products_price ON products(price);
CREATE INDEX idx_products_category_price ON products(category, price);

COMMENT ON TABLE products IS 'Product catalog with 10 categories and INR pricing';
COMMENT ON COLUMN products.price IS 'Product price in Indian Rupees (₹99 - ₹50,000)';


-- =============================================================================
-- TABLE: sessions
-- =============================================================================
-- User browsing sessions with device and browser metadata.
-- =============================================================================

CREATE TABLE sessions (
    session_id      VARCHAR(10)     PRIMARY KEY,
    user_id         VARCHAR(10)     NOT NULL,
    login_time      TIMESTAMP       NOT NULL,
    logout_time     TIMESTAMP       NOT NULL,
    device          VARCHAR(10)     NOT NULL,
    browser         VARCHAR(10)     NOT NULL,

    -- Foreign Keys
    CONSTRAINT fk_sessions_user
        FOREIGN KEY (user_id) REFERENCES users(user_id)
        ON DELETE CASCADE ON UPDATE CASCADE,

    -- Constraints
    CONSTRAINT chk_sessions_logout_after_login
        CHECK (logout_time > login_time),
    CONSTRAINT chk_sessions_device
        CHECK (device IN ('Mobile', 'Desktop', 'Tablet')),
    CONSTRAINT chk_sessions_browser
        CHECK (browser IN ('Chrome', 'Edge', 'Firefox', 'Safari'))
);

-- Indexes for sessions
CREATE INDEX idx_sessions_user_id ON sessions(user_id);
CREATE INDEX idx_sessions_login_time ON sessions(login_time);
CREATE INDEX idx_sessions_device ON sessions(device);
CREATE INDEX idx_sessions_browser ON sessions(browser);
CREATE INDEX idx_sessions_user_login ON sessions(user_id, login_time);

COMMENT ON TABLE sessions IS 'User browsing sessions with device/browser info';
COMMENT ON COLUMN sessions.login_time IS 'Session start timestamp';
COMMENT ON COLUMN sessions.logout_time IS 'Session end timestamp (always after login_time)';


-- =============================================================================
-- TABLE: orders
-- =============================================================================
-- Customer orders with Indian payment methods and statuses.
-- =============================================================================

CREATE TABLE orders (
    order_id        VARCHAR(10)     PRIMARY KEY,
    user_id         VARCHAR(10)     NOT NULL,
    order_date      DATE            NOT NULL,
    payment_method  VARCHAR(15)     NOT NULL,
    payment_status  VARCHAR(10)     NOT NULL,
    total_amount    NUMERIC(12, 2)  NOT NULL,

    -- Foreign Keys
    CONSTRAINT fk_orders_user
        FOREIGN KEY (user_id) REFERENCES users(user_id)
        ON DELETE CASCADE ON UPDATE CASCADE,

    -- Constraints
    CONSTRAINT chk_orders_payment_method
        CHECK (payment_method IN ('UPI', 'Credit Card', 'Debit Card', 'Net Banking', 'COD')),
    CONSTRAINT chk_orders_payment_status
        CHECK (payment_status IN ('Paid', 'Pending', 'Refunded', 'Failed')),
    CONSTRAINT chk_orders_total_non_negative
        CHECK (total_amount >= 0)
);

-- Indexes for orders
CREATE INDEX idx_orders_user_id ON orders(user_id);
CREATE INDEX idx_orders_order_date ON orders(order_date);
CREATE INDEX idx_orders_payment_method ON orders(payment_method);
CREATE INDEX idx_orders_payment_status ON orders(payment_status);
CREATE INDEX idx_orders_user_date ON orders(user_id, order_date);
CREATE INDEX idx_orders_date_status ON orders(order_date, payment_status);

COMMENT ON TABLE orders IS 'Customer purchase orders with payment information';
COMMENT ON COLUMN orders.total_amount IS 'Total order value in Indian Rupees';


-- =============================================================================
-- TABLE: order_items
-- =============================================================================
-- Individual line items within each order.
-- =============================================================================

CREATE TABLE order_items (
    item_id         VARCHAR(12)     PRIMARY KEY,
    order_id        VARCHAR(10)     NOT NULL,
    product_id      VARCHAR(10)     NOT NULL,
    quantity        INTEGER         NOT NULL,
    unit_price      NUMERIC(10, 2)  NOT NULL,

    -- Foreign Keys
    CONSTRAINT fk_order_items_order
        FOREIGN KEY (order_id) REFERENCES orders(order_id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_order_items_product
        FOREIGN KEY (product_id) REFERENCES products(product_id)
        ON DELETE RESTRICT ON UPDATE CASCADE,

    -- Constraints
    CONSTRAINT chk_order_items_quantity_positive
        CHECK (quantity > 0 AND quantity <= 10),
    CONSTRAINT chk_order_items_price_positive
        CHECK (unit_price > 0)
);

-- Indexes for order_items
CREATE INDEX idx_order_items_order_id ON order_items(order_id);
CREATE INDEX idx_order_items_product_id ON order_items(product_id);
CREATE INDEX idx_order_items_order_product ON order_items(order_id, product_id);

COMMENT ON TABLE order_items IS 'Individual line items within customer orders';
COMMENT ON COLUMN order_items.unit_price IS 'Price per unit at time of purchase (INR)';


-- =============================================================================
-- TABLE: events
-- =============================================================================
-- User behaviour events tracking the full customer journey.
-- =============================================================================

CREATE TABLE events (
    event_id        VARCHAR(12)     PRIMARY KEY,
    user_id         VARCHAR(10)     NOT NULL,
    session_id      VARCHAR(10)     NOT NULL,
    event_name      VARCHAR(20)     NOT NULL,
    event_time      TIMESTAMP       NOT NULL,

    -- Foreign Keys
    CONSTRAINT fk_events_user
        FOREIGN KEY (user_id) REFERENCES users(user_id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_events_session
        FOREIGN KEY (session_id) REFERENCES sessions(session_id)
        ON DELETE CASCADE ON UPDATE CASCADE,

    -- Constraints
    CONSTRAINT chk_events_event_name
        CHECK (event_name IN ('Login', 'Search', 'View Product', 'Add To Cart',
                              'Remove From Cart', 'Checkout', 'Purchase', 'Logout'))
);

-- Indexes for events
CREATE INDEX idx_events_user_id ON events(user_id);
CREATE INDEX idx_events_session_id ON events(session_id);
CREATE INDEX idx_events_event_name ON events(event_name);
CREATE INDEX idx_events_event_time ON events(event_time);
CREATE INDEX idx_events_user_event ON events(user_id, event_name);
CREATE INDEX idx_events_session_time ON events(session_id, event_time);
CREATE INDEX idx_events_name_time ON events(event_name, event_time);

COMMENT ON TABLE events IS 'User behaviour events tracking customer journey funnel';
COMMENT ON COLUMN events.event_name IS 'Type of user action (Login through Purchase/Logout)';


-- =============================================================================
-- SUMMARY
-- =============================================================================
-- Tables: 6 (users, products, sessions, orders, order_items, events)
-- Foreign Keys: 6
-- Indexes: 28
-- CHECK Constraints: 15
-- NOT NULL Constraints: All columns
-- =============================================================================
