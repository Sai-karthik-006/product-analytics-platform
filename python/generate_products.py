"""
Product Data Generator Module
===============================

Generates realistic product catalog data for the Product Analytics Dashboard.
Produces 500 products across 10 categories with Indian market pricing.

Author: Product Analytics Team
Version: 1.0.0
"""

import numpy as np
import pandas as pd

from config import (
    NUM_PRODUCTS,
    RANDOM_SEED,
    PRODUCT_CATEGORIES,
    CATEGORY_PRICE_RANGES,
    PRODUCT_NAMES,
    MIN_STOCK,
    MAX_STOCK,
    OUTPUT_FILES,
)
from utils import (
    setup_logger,
    export_to_csv,
    timer_decorator,
    generate_unique_ids,
    validate_dataframe,
    print_dataframe_summary,
)

logger = setup_logger(__name__)


def _get_products_for_category(
    category: str,
    count: int,
    rng: np.random.Generator,
) -> list[str]:
    """
    Get product names for a specific category.

    If more products are needed than available templates, appends variant
    suffixes (e.g., 'Premium', 'Pro', 'Lite') to create unique names.

    Args:
        category: Product category name.
        count: Number of product names needed.
        rng: NumPy random generator.

    Returns:
        List of unique product name strings.
    """
    base_names = PRODUCT_NAMES.get(category, [])
    variants = ["Premium", "Pro", "Lite", "Plus", "Max", "Ultra", "Mini", "Elite", "Classic", "Neo"]

    products = []
    for i in range(count):
        if i < len(base_names):
            products.append(base_names[i])
        else:
            # Create variant by combining base name with suffix
            base = rng.choice(base_names)
            variant = rng.choice(variants)
            products.append(f"{base} {variant}")

    return products


def _generate_realistic_price(
    category: str,
    rng: np.random.Generator,
) -> float:
    """
    Generate a realistic price for a product in the given category.

    Uses category-specific price ranges and a log-normal distribution
    to simulate real-world pricing patterns (more products at lower prices).

    Args:
        category: Product category for price range lookup.
        rng: NumPy random generator.

    Returns:
        Price rounded to nearest rupee.
    """
    min_price, max_price = CATEGORY_PRICE_RANGES[category]

    # Use log-normal distribution for realistic price spread
    # Most products cluster at lower prices, few at premium prices
    log_min = np.log(min_price)
    log_max = np.log(max_price)
    log_mean = (log_min + log_max) / 2
    log_std = (log_max - log_min) / 4

    price = np.exp(rng.normal(log_mean, log_std))
    price = np.clip(price, min_price, max_price)

    # Round to common pricing patterns (e.g., ₹999, ₹1499, ₹2999)
    if price > 500:
        price = round(price / 100) * 100 - 1  # e.g., 999, 1499, 2999
    else:
        price = round(price)

    return max(price, min_price)


@timer_decorator
def generate_products() -> pd.DataFrame:
    """
    Generate the complete products dataset.

    Creates 500 products distributed across 10 categories with:
    - Unique product IDs
    - Realistic product names per category
    - Category-appropriate pricing (₹99 to ₹50,000)
    - Stock levels following realistic inventory patterns

    Returns:
        DataFrame containing all product records.
    """
    rng = np.random.default_rng(RANDOM_SEED)
    logger.info(f"Generating {NUM_PRODUCTS:,} products...")

    # Distribute products across categories (50 per category on average)
    # Some categories have more products than others (realistic)
    category_distribution = {
        "Electronics": 70,
        "Fashion": 65,
        "Books": 55,
        "Home": 45,
        "Kitchen": 45,
        "Beauty": 50,
        "Sports": 45,
        "Furniture": 40,
        "Accessories": 45,
        "Groceries": 40,
    }

    # Adjust to exactly NUM_PRODUCTS
    total = sum(category_distribution.values())
    if total != NUM_PRODUCTS:
        diff = NUM_PRODUCTS - total
        # Add/subtract from the largest category
        category_distribution["Electronics"] += diff

    # Generate product IDs
    product_ids = generate_unique_ids("PRD", NUM_PRODUCTS)

    # Generate products per category
    all_names: list[str] = []
    all_categories: list[str] = []
    all_prices: list[float] = []
    all_stocks: list[int] = []

    idx = 0
    for category, count in category_distribution.items():
        # Generate product names
        names = _get_products_for_category(category, count, rng)
        all_names.extend(names)

        # Assign category
        all_categories.extend([category] * count)

        # Generate prices
        prices = [_generate_realistic_price(category, rng) for _ in range(count)]
        all_prices.extend(prices)

        # Generate stock levels (log-normal distribution - most items moderately stocked)
        stocks = rng.integers(MIN_STOCK, MAX_STOCK, size=count)
        all_stocks.extend(stocks.tolist())

        idx += count

    # Assemble DataFrame
    df = pd.DataFrame({
        "product_id": product_ids,
        "product_name": all_names,
        "category": all_categories,
        "price": all_prices,
        "stock": all_stocks,
    })

    # Ensure prices are positive and properly formatted
    df["price"] = df["price"].clip(lower=99.0).round(2)

    # Validate
    validate_dataframe(
        df,
        ["product_id", "product_name", "category", "price", "stock"],
        "Products",
    )

    # Export to CSV
    filepath = export_to_csv(df, OUTPUT_FILES["products"])
    logger.info(f"Products dataset exported to: {filepath}")

    # Print summary
    print_dataframe_summary(df, "Products")
    logger.info(f"Category distribution:\n{df['category'].value_counts().to_string()}")

    return df


if __name__ == "__main__":
    df_products = generate_products()
    print(df_products.head(10))
    print(f"\nTotal products: {len(df_products):,}")
    print(f"\nPrice statistics:\n{df_products['price'].describe()}")
    print(f"\nCategory distribution:\n{df_products['category'].value_counts()}")
