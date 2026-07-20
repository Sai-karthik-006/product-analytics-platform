# Product Analytics Dashboard

A production-grade data analytics platform that generates realistic e-commerce datasets, provides advanced SQL analytics, and powers business intelligence dashboards in Power BI.

Built to simulate the analytics infrastructure of companies like Amazon, Flipkart, and Swiggy — with Indian market demographics, UPI-dominant payments, and real user behaviour patterns.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    DATA GENERATION PIPELINE                       │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  config.py ──► generate_users.py ──► generate_products.py        │
│                       │                       │                   │
│                       ▼                       ▼                   │
│              generate_sessions.py    generate_orders.py           │
│                       │                       │                   │
│                       ▼                       ▼                   │
│              generate_events.py ──► data_validator.py             │
│                                                                   │
├─────────────────────────────────────────────────────────────────┤
│                         OUTPUT                                    │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  datasets/*.csv ──► PostgreSQL ──► Power BI Dashboard            │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
```

---

## Folder Structure

```
Product-Analytics-Dashboard/
│
├── database/
│   ├── schema.sql              # PostgreSQL table definitions
│   ├── analysis_queries.sql    # 55 advanced analytical queries
│   └── import_data.sql         # CSV import commands
│
├── datasets/                   # Generated CSV files (git-ignored)
│   ├── users.csv
│   ├── products.csv
│   ├── sessions.csv
│   ├── orders.csv
│   ├── order_items.csv
│   └── events.csv
│
├── python/
│   ├── config.py               # Centralized configuration
│   ├── utils.py                # Shared utilities
│   ├── generate_users.py       # User data generator
│   ├── generate_products.py    # Product catalog generator
│   ├── generate_sessions.py    # Session data generator
│   ├── generate_orders.py      # Order & order items generator
│   ├── generate_events.py      # User behaviour event generator
│   ├── data_validator.py       # Data quality validation
│   └── main.py                 # Pipeline orchestrator
│
├── powerbi/                    # Power BI report files
├── images/                     # Dashboard screenshots & ER diagram
├── requirements.txt            # Python dependencies
├── .gitignore
└── README.md
```

---

## ER Diagram

```
┌──────────────┐       ┌──────────────┐       ┌──────────────────┐
│    users     │       │   products   │       │     sessions     │
├──────────────┤       ├──────────────┤       ├──────────────────┤
│ *user_id     │       │ *product_id  │       │ *session_id      │
│  full_name   │       │  product_name│       │  user_id (FK)    │
│  email (UQ)  │       │  category    │       │  login_time      │
│  gender      │       │  price       │       │  logout_time     │
│  city        │       │  stock       │       │  device          │
│  signup_date │       └──────┬───────┘       │  browser         │
│  acq_channel │              │               └────────┬─────────┘
└──────┬───────┘              │                        │
       │                      │                        │
       │         ┌────────────┼────────────┐           │
       │         │            │            │           │
       ▼         │            ▼            │           ▼
┌──────────────┐ │  ┌──────────────────┐   │  ┌──────────────────┐
│    orders    │ │  │   order_items    │   │  │     events       │
├──────────────┤ │  ├──────────────────┤   │  ├──────────────────┤
│ *order_id    │ │  │ *item_id         │   │  │ *event_id        │
│  user_id(FK) │◄┘  │  order_id (FK)   │   │  │  user_id (FK)   │
│  order_date  │    │  product_id (FK) │   │  │  session_id (FK) │
│  pay_method  │    │  quantity        │   │  │  event_name      │
│  pay_status  │    │  unit_price      │   │  │  event_time      │
│  total_amount│    └──────────────────┘   │  └──────────────────┘
└──────────────┘                           │
       ▲                                   │
       │                                   │
       └───────────────────────────────────┘
```

**Relationships:**

- `users` 1:N `sessions`
- `users` 1:N `orders`
- `users` 1:N `events`
- `sessions` 1:N `events`
- `orders` 1:N `order_items`
- `products` 1:N `order_items`

---

## Dataset Description

| Table       | Rows    | Description                               |
| ----------- | ------- | ----------------------------------------- |
| users       | 10,000  | Registered users with Indian demographics |
| products    | 500     | Product catalog across 10 categories      |
| sessions    | 80,000  | User browsing sessions with device info   |
| orders      | 40,000  | Customer orders with payment details      |
| order_items | 120,000 | Individual line items per order           |
| events      | 300,000 | User behaviour tracking (funnel events)   |

**Total Records: 550,500**

---

## Key Performance Indicators (KPIs)

| Category    | Metrics                                            |
| ----------- | -------------------------------------------------- |
| Engagement  | DAU, WAU, MAU, Stickiness Ratio                    |
| Retention   | Cohort Retention, Churn Rate, Repeat Purchase Rate |
| Revenue     | Total Revenue, MoM Growth, ARPU, AOV, CLV          |
| Conversion  | Conversion Rate, Cart Abandonment, Funnel Drop-off |
| Product     | Top Products, Category Revenue, Inventory Health   |
| Acquisition | Channel Performance, CAC Efficiency, Signup Trends |

---

## How to Run

### Prerequisites

- Python 3.12+
- PostgreSQL 15+ (optional, for database import)
- Power BI Desktop (optional, for visualization)

### Step 1: Install Dependencies

```bash
cd Product-Analytics-Dashboard
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # Linux/Mac
pip install -r requirements.txt
```

### Step 2: Generate Datasets

```bash
cd python
python main.py
```

This will:

1. Generate all 6 datasets (550,500 records)
2. Save CSV files to the `datasets/` directory
3. Run data validation (20+ quality checks)
4. Print pipeline summary with timing

Expected runtime: 30-60 seconds.

### Step 3: Import into PostgreSQL (Optional)

```bash
# Create database
createdb product_analytics

# Create schema
psql -d product_analytics -f database/schema.sql

# Import CSV data
psql -d product_analytics -f database/import_data.sql
```

### Step 4: Run Analytics Queries

```bash
psql -d product_analytics -f database/analysis_queries.sql
```

---

## Power BI Instructions

1. Open Power BI Desktop
2. Click **Get Data** → **Text/CSV**
3. Import all 6 CSV files from the `datasets/` folder
4. Create relationships using the ER diagram above
5. Build dashboards with the KPIs listed

**Suggested Dashboard Pages:**

- Executive Overview (Revenue, Users, Growth)
- Funnel Analysis (Conversion, Abandonment)
- Product Performance (Top Products, Category Mix)
- User Behaviour (Sessions, Devices, Engagement)
- Retention & Cohort Analysis

---

## SQL Analytics

The `analysis_queries.sql` file contains 55 production-grade queries covering:

- **Active Users:** DAU, WAU, MAU, Stickiness
- **Retention:** Cohort analysis, churn rate, repeat purchase
- **Revenue:** Monthly trends, MoM growth, running totals, 7/30-day moving averages
- **Products:** Top sellers, category performance, cross-sell, inventory health
- **Customers:** CLV, ARPU, AOV, segmentation (RFM), power users
- **Conversion:** Full funnel, cart abandonment, session-to-order by device
- **Payments:** Method distribution, failure rates, refund analysis
- **Advanced:** Z-score anomaly detection, event sequence patterns, price elasticity

**Techniques Used:** Window Functions, CTEs, Ranking, Running Totals, PERCENTILE_CONT, CORR, NTILE, Date Functions, Subqueries, CASE expressions.

---

## Tech Stack

| Layer           | Technology            |
| --------------- | --------------------- |
| Language        | Python 3.12+          |
| Data Processing | Pandas, NumPy         |
| Data Generation | Faker (Indian locale) |
| Database        | PostgreSQL 15+        |
| Visualization   | Power BI              |
| Version Control | Git + GitHub          |

---

## Code Quality

- Type hints on all functions
- Docstrings (Google style)
- Modular architecture (single responsibility)
- Logging with structured output
- Exception handling with graceful failures
- Data validation pipeline
- PEP 8 compliance
- Reproducible output (seeded random generators)

---

## Future Improvements

- [ ] Add Airflow DAGs for scheduled data refresh
- [ ] Implement incremental data generation (append mode)
- [ ] Add dbt models for transformation layer
- [ ] Create Streamlit dashboard as Power BI alternative
- [ ] Add A/B testing event simulation
- [ ] Implement real-time event streaming with Kafka
- [ ] Add product recommendation engine data
- [ ] Create CI/CD pipeline with GitHub Actions
- [ ] Add data lineage tracking
- [ ] Implement data masking for PII compliance

---

## License

MIT License. Free for educational and commercial use.
