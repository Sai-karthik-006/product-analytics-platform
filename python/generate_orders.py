"""
Order Data Generator Module
==============================

Generates realistic order and order_items data for the Product Analytics Dashboard.
Produces 40,000 orders and 120,000 order items with Indian payment patterns.

Author: Product Analytics Team
Version: 1.0.0
"""

import numpy as np
import pandas as pd

from config import (
    NUM_ORDERS,
    NUM_ORDER_ITEMS,
    NUM_USERS,
    RANDOM_SEED,
    PAYMENT_METHODS,
    PAYMENT_METHOD_WEIGHTS,
    PAYMENT_STATUSES,
    PAYMENT_STATUS_WEIGHTS,
    MIN_ITEMS_PER_ORDER,
    MAX_ITEMS_PER_ORDER,
    DATA_START_DATE,
    DATA_END_DATE,
    OUTPUT_FILES,
)
from utils import (
    setup_logger,
    export_to_csv,
    timer_decorator,
    generate_unique_ids,
    weighted_random_choice,
    random_dates_between,
    validate_dataframe,
    print_dataframe_summary,
)

logger = setup_logger(__name__)


def _distribute_items_across_orders(
    rng: np.random.Generator,
    num_orders: int,
    total_items: int,
) -> list[int]:
    """
    Distribute order items across orders (1-5 items per order).

    Ensures the total number of items matches the target while keeping
    each order within the 1-5 items range.

    Args:
        rng: NumPy random generator.
        num_orders: Total number of orders.
        total_items: Target total number of order items.

    Returns:
        List of item counts per order.
    """
    # Average items per order to hit target
    avg_items = total_items / num_orders  # 3.0

    # Generate initial distribution using a shifted Poisson
    items_per_order = rng.poisson(lam=avg_items - 1, size=num_orders) + 1
    items_per_order = np.clip(items_per_order, MIN_ITEMS_PER_ORDER, MAX_ITEMS_PER_ORDER)

    # Adjust to meet exact target
    current_total = items_per_order.sum()
    diff = total_items - current_total

    if diff > 0:
        # Need more items: increment random orders that have room
        eligible = np.where(items_per_order < MAX_ITEMS_PER_ORDER)[0]
        if len(eligible) > 0:
            to_increment = rng.choice(eligible, size=min(diff, len(eligible)), replace=False)
            items_per_order[to_increment] += 1
    elif diff < 0:
        # Too many items: decrement random orders that have room
        eligible = np.where(items_per_order > MIN_ITEMS_PER_ORDER)[0]
        if len(eligible) > 0:
            to_decrement = rng.choice(eligible, size=min(abs(diff), len(eligible)), replace=False)
            items_per_order[to_decrement] -= 1

    return items_per_order.tolist()


@timer_decorator
def generate_orders(
    users_df: pd.DataFrame | None = None,
    products_df: pd.DataFrame | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Generate orders and order_items datasets.

    Creates 40,000 orders with:
    - Unique order IDs
    - User IDs (frequent buyers get more orders)
    - Order dates within simulation window
    - Payment method and status (Indian payment patterns: UPI dominant)
    - Computed total amounts

    Creates 120,000 order items with:
    - Unique item IDs
    - Order-item relationships (1-5 items per order)
    - Product IDs from catalog
    - Quantities (1-4 per item)
    - Unit prices matching product catalog

    Args:
        users_df: Optional users DataFrame for user_id reference.
        products_df: Optional products DataFrame for product_id/price reference.

    Returns:
        Tuple of (orders_df, order_items_df).
    """
    rng = np.random.default_rng(RANDOM_SEED + 3)
    logger.info(f"Generating {NUM_ORDERS:,} orders and {NUM_ORDER_ITEMS:,} order items...")

    # =========================================================================
    # ORDERS GENERATION
    # =========================================================================

    # Generate order IDs
    order_ids = generate_unique_ids("ORD", NUM_ORDERS)

    # Get user IDs (power-law: some users order frequently)
    if users_df is not None:
        user_id_pool = users_df["user_id"].values
        num_users = len(user_id_pool)
    else:
        user_id_pool = np.array(generate_unique_ids("USR", NUM_USERS))
        num_users = NUM_USERS

    # Only ~60% of users place orders (realistic conversion)
    active_buyers = int(num_users * 0.60)
    buyer_indices = rng.choice(num_users, size=active_buyers, replace=False)

    # Distribute orders among buyers (power-law)
    weights = 1.0 / (np.arange(1, active_buyers + 1) ** 0.6)
    weights = weights / weights.sum()
    order_user_indices = rng.choice(buyer_indices, size=NUM_ORDERS, p=weights)
    user_ids = user_id_pool[order_user_indices]

    # Generate order dates
    order_dates = random_dates_between(
        rng,
        pd.Timestamp(DATA_START_DATE),
        pd.Timestamp(DATA_END_DATE),
        size=NUM_ORDERS,
    )

    # Generate payment methods (UPI dominant in India)
    payment_methods = weighted_random_choice(
        rng, PAYMENT_METHODS, PAYMENT_METHOD_WEIGHTS, size=NUM_ORDERS
    )

    # Generate payment statuses
    payment_statuses = weighted_random_choice(
        rng, PAYMENT_STATUSES, PAYMENT_STATUS_WEIGHTS, size=NUM_ORDERS
    )

    # =========================================================================
    # ORDER ITEMS GENERATION
    # =========================================================================

    # Distribute items across orders
    items_per_order = _distribute_items_across_orders(rng, NUM_ORDERS, NUM_ORDER_ITEMS)

    # Get product IDs and prices
    if products_df is not None:
        product_id_pool = products_df["product_id"].values
        product_prices = products_df.set_index("product_id")["price"].to_dict()
    else:
        from config import NUM_PRODUCTS
        product_id_pool = np.array(generate_unique_ids("PRD", NUM_PRODUCTS))
        product_prices = {pid: rng.uniform(99, 50000) for pid in product_id_pool}

    # Generate item-level data
    item_ids_list: list[str] = []
    item_order_ids: list[str] = []
    item_product_ids: list[str] = []
    item_quantities: list[int] = []
    item_unit_prices: list[float] = []

    item_counter = 1
    for order_idx, num_items in enumerate(items_per_order):
        order_id = order_ids[order_idx]

        # Select products for this order (no duplicates within same order)
        if num_items <= len(product_id_pool):
            selected_products = rng.choice(
                product_id_pool, size=num_items, replace=False
            )
        else:
            selected_products = rng.choice(
                product_id_pool, size=num_items, replace=True
            )

        for product_id in selected_products:
            item_ids_list.append(f"ITM{str(item_counter).zfill(7)}")
            item_order_ids.append(order_id)
            item_product_ids.append(product_id)
            item_quantities.append(int(rng.integers(1, 5)))
            item_unit_prices.append(round(product_prices[product_id], 2))
            item_counter += 1

    # Build order_items DataFrame
    order_items_df = pd.DataFrame({
        "item_id": item_ids_list,
        "order_id": item_order_ids,
        "product_id": item_product_ids,
        "quantity": item_quantities,
        "unit_price": item_unit_prices,
    })

    # Calculate total_amount per order
    order_items_df["line_total"] = order_items_df["quantity"] * order_items_df["unit_price"]
    order_totals = order_items_df.groupby("order_id")["line_total"].sum().reset_index()
    order_totals.columns = ["order_id", "total_amount"]

    # Build orders DataFrame
    orders_df = pd.DataFrame({
        "order_id": order_ids,
        "user_id": user_ids,
        "order_date": order_dates,
        "payment_method": payment_methods,
        "payment_status": payment_statuses,
    })

    # Merge total amounts
    orders_df = orders_df.merge(order_totals, on="order_id", how="left")
    orders_df["total_amount"] = orders_df["total_amount"].fillna(0).round(2)

    # Format dates
    orders_df["order_date"] = pd.to_datetime(orders_df["order_date"]).dt.strftime("%Y-%m-%d")

    # Drop helper column from order_items
    order_items_df = order_items_df.drop(columns=["line_total"])

    # =========================================================================
    # VALIDATION & EXPORT
    # =========================================================================

    validate_dataframe(
        orders_df,
        ["order_id", "user_id", "order_date", "payment_method", "payment_status", "total_amount"],
        "Orders",
    )
    validate_dataframe(
        order_items_df,
        ["item_id", "order_id", "product_id", "quantity", "unit_price"],
        "Order Items",
    )

    # Export to CSV
    orders_path = export_to_csv(orders_df, OUTPUT_FILES["orders"])
    items_path = export_to_csv(order_items_df, OUTPUT_FILES["order_items"])
    logger.info(f"Orders exported to: {orders_path}")
    logger.info(f"Order items exported to: {items_path}")

    # Print summaries
    print_dataframe_summary(orders_df, "Orders")
    print_dataframe_summary(order_items_df, "Order Items")

    logger.info(f"Average items per order: {len(order_items_df) / len(orders_df):.2f}")
    logger.info(f"Average order value: ₹{orders_df['total_amount'].mean():,.2f}")
    logger.info(f"Unique buyers: {orders_df['user_id'].nunique():,}")

    return orders_df, order_items_df


if __name__ == "__main__":
    orders_df, order_items_df = generate_orders()
    print("\n=== ORDERS ===")
    print(orders_df.head(10))
    print(f"\nTotal orders: {len(orders_df):,}")
    print(f"\n=== ORDER ITEMS ===")
    print(order_items_df.head(10))
    print(f"\nTotal order items: {len(order_items_df):,}")
