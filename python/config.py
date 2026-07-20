"""
Configuration Module for Product Analytics Dashboard
=====================================================

Centralizes all constants, parameters, and configuration settings
used across the data generation pipeline.

Author: Product Analytics Team
Version: 1.0.0
"""

import os
from pathlib import Path
from datetime import datetime


# =============================================================================
# PATH CONFIGURATION
# =============================================================================

# Project root directory
PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent

# Output directory for generated CSV datasets
DATASETS_DIR: Path = PROJECT_ROOT / "datasets"

# Database scripts directory
DATABASE_DIR: Path = PROJECT_ROOT / "database"

# Ensure output directories exist
DATASETS_DIR.mkdir(parents=True, exist_ok=True)


# =============================================================================
# DATASET SIZE CONFIGURATION
# =============================================================================

NUM_USERS: int = 10_000
NUM_PRODUCTS: int = 500
NUM_SESSIONS: int = 80_000
NUM_ORDERS: int = 40_000
NUM_ORDER_ITEMS: int = 120_000
NUM_EVENTS: int = 300_000


# =============================================================================
# RANDOM SEED (for reproducibility)
# =============================================================================

RANDOM_SEED: int = 42


# =============================================================================
# DATE RANGE CONFIGURATION
# =============================================================================

# Simulation window: 1 year of data
DATA_START_DATE: datetime = datetime(2024, 1, 1)
DATA_END_DATE: datetime = datetime(2024, 12, 31)


# =============================================================================
# USER CONFIGURATION
# =============================================================================

INDIAN_CITIES: list[str] = [
    "Hyderabad",
    "Bangalore",
    "Chennai",
    "Mumbai",
    "Delhi",
    "Pune",
    "Visakhapatnam",
    "Vijayawada",
    "Kolkata",
    "Ahmedabad",
]

ACQUISITION_CHANNELS: list[str] = [
    "Google",
    "Facebook",
    "Instagram",
    "LinkedIn",
    "Referral",
    "Organic",
]

GENDERS: list[str] = ["Male", "Female", "Non-Binary"]
GENDER_WEIGHTS: list[float] = [0.48, 0.48, 0.04]


# =============================================================================
# PRODUCT CONFIGURATION
# =============================================================================

PRODUCT_CATEGORIES: list[str] = [
    "Electronics",
    "Fashion",
    "Books",
    "Home",
    "Kitchen",
    "Beauty",
    "Sports",
    "Furniture",
    "Accessories",
    "Groceries",
]

# Price range in INR
MIN_PRICE: float = 99.0
MAX_PRICE: float = 50_000.0

# Category-wise price ranges (min, max) for realistic pricing
CATEGORY_PRICE_RANGES: dict[str, tuple[float, float]] = {
    "Electronics": (999.0, 50_000.0),
    "Fashion": (299.0, 15_000.0),
    "Books": (99.0, 2_500.0),
    "Home": (199.0, 25_000.0),
    "Kitchen": (149.0, 12_000.0),
    "Beauty": (99.0, 5_000.0),
    "Sports": (199.0, 20_000.0),
    "Furniture": (1_999.0, 50_000.0),
    "Accessories": (99.0, 8_000.0),
    "Groceries": (99.0, 3_000.0),
}

# Stock range per product
MIN_STOCK: int = 10
MAX_STOCK: int = 1_000

# Realistic product name templates per category
PRODUCT_NAMES: dict[str, list[str]] = {
    "Electronics": [
        "Wireless Bluetooth Earbuds", "Smart LED TV 43 Inch", "Laptop Stand Aluminium",
        "Power Bank 20000mAh", "USB-C Hub 7-in-1", "Mechanical Keyboard RGB",
        "Wireless Mouse Ergonomic", "Portable SSD 1TB", "Smart Watch Fitness",
        "Noise Cancelling Headphones", "Webcam HD 1080p", "Tablet 10 Inch",
        "Bluetooth Speaker Portable", "Gaming Mouse Pad XL", "Monitor 27 Inch 4K",
        "Smartphone Tripod Stand", "Wireless Charger Pad", "External Hard Drive 2TB",
        "Mini Projector HD", "Smart Home Hub", "Ring Doorbell Camera",
        "Drone Camera 4K", "VR Headset", "E-Reader 8 Inch",
        "Action Camera Waterproof", "Dash Cam Full HD", "Smart Plug WiFi",
        "Portable Monitor 15.6", "Graphic Tablet Drawing", "Robot Vacuum Cleaner",
    ],
    "Fashion": [
        "Cotton Casual T-Shirt", "Slim Fit Denim Jeans", "Formal Blazer Men",
        "Kurta Pajama Set", "Running Shoes Lightweight", "Leather Belt Genuine",
        "Polo T-Shirt Premium", "Chinos Trouser Stretch", "Saree Silk Traditional",
        "Sneakers White Casual", "Hoodie Winter Fleece", "Formal Shirt Cotton",
        "Lehenga Choli Designer", "Sports Shoes Running", "Jacket Bomber Style",
        "Palazzo Pants Women", "Anarkali Suit Embroidered", "Track Pants Joggers",
        "Ethnic Wear Kurta", "Sandals Leather Comfort", "Dress Floral Print",
        "Shorts Bermuda Cotton", "Sweatshirt Oversized", "Dupatta Chanderi Silk",
        "Loafers Casual Men",
    ],
    "Books": [
        "The Psychology of Money", "Atomic Habits", "Sapiens: A Brief History",
        "Rich Dad Poor Dad", "Deep Work", "The Alchemist",
        "Thinking Fast and Slow", "Zero to One", "The Lean Startup",
        "Ikigai: Japanese Secret", "Start With Why", "The Power of Habit",
        "Mindset: New Psychology", "Subtle Art of Not Caring", "The 5 AM Club",
        "Man Search for Meaning", "How to Win Friends", "The Intelligent Investor",
        "Educated: A Memoir", "Becoming: Michelle Obama", "Digital Fortress",
        "Wings of Fire", "The White Tiger", "India After Gandhi",
        "Train to Pakistan",
    ],
    "Home": [
        "Bedsheet Double King Size", "Curtain Blackout 7ft", "Wall Clock Modern",
        "Table Lamp LED Study", "Photo Frame Set of 5", "Cushion Cover Set",
        "Door Mat Welcome", "Artificial Plant Decorative", "Wall Shelf Floating",
        "Scented Candle Set", "Bean Bag Cover XXL", "Carpet Runner 5ft",
        "Mirror Wall Mounted", "Storage Box Organizer", "Towel Set Cotton",
        "Pillow Memory Foam", "Mattress Protector", "Air Freshener Automatic",
        "Shoe Rack 4 Layer", "Clothes Hanger Set",
    ],
    "Kitchen": [
        "Non-Stick Cookware Set", "Pressure Cooker 5L", "Mixer Grinder 750W",
        "Water Bottle Steel 1L", "Lunch Box Stainless", "Gas Stove 3 Burner",
        "Chopping Board Bamboo", "Storage Container Set", "Frying Pan Cast Iron",
        "Electric Kettle 1.5L", "Dinner Set Ceramic 21pc", "Knife Set 5 Piece",
        "Induction Cooktop", "Air Fryer Digital 4.5L", "Microwave Oven 20L",
        "Coffee Maker Drip", "Juicer Centrifugal", "Food Processor 600W",
        "Roti Maker Electric", "Spice Rack Revolving",
    ],
    "Beauty": [
        "Face Wash Gel Cleanser", "Sunscreen SPF 50 Matte", "Hair Oil Coconut 200ml",
        "Lipstick Matte Finish", "Foundation Liquid Medium", "Moisturizer Daily Cream",
        "Shampoo Anti Dandruff", "Perfume Eau De Toilette", "Face Serum Vitamin C",
        "Eye Liner Waterproof", "Beard Oil Natural", "Nail Polish Gel Set",
        "Body Lotion Aloe Vera", "Hair Straightener Ceramic", "Compact Powder Matte",
        "Kajal Smudge Proof", "Face Mask Sheet Pack", "Deodorant Roll On",
        "Hair Dryer 1200W", "Trimmer Cordless Men",
    ],
    "Sports": [
        "Yoga Mat 6mm Anti Slip", "Dumbbell Set 10kg Pair", "Resistance Band Set",
        "Skipping Rope Speed", "Cricket Bat English Willow", "Football Size 5",
        "Badminton Racket Pair", "Gym Gloves Leather", "Cycling Gloves Padded",
        "Protein Shaker Bottle", "Tennis Ball Pack of 3", "Swimming Goggles UV",
        "Pull Up Bar Doorway", "Ab Roller Wheel", "Wrist Support Band",
        "Knee Cap Support Pair", "Boxing Gloves 12oz", "Table Tennis Set",
        "Volleyball Net Standard", "Sports Bag Gym Duffel",
    ],
    "Furniture": [
        "Office Chair Ergonomic", "Study Table with Drawers", "Bookshelf 5 Tier",
        "TV Unit Entertainment Center", "Sofa Set 3 Seater Fabric", "Dining Table 4 Seater",
        "Wardrobe 3 Door Mirror", "Bed Frame Queen Size", "Computer Desk L-Shaped",
        "Shoe Cabinet 3 Door", "Coffee Table Glass Top", "Dressing Table Mirror",
        "Folding Chair Metal", "Side Table Round", "Recliner Chair Leather",
        "Bunk Bed Kids Metal", "Bar Stool Height Adjustable", "Garden Bench Wooden",
        "Console Table Entryway", "Standing Desk Adjustable",
    ],
    "Accessories": [
        "Wrist Watch Analog Men", "Sunglasses UV Protection", "Wallet Leather Bifold",
        "Backpack Laptop 15.6 Inch", "Umbrella Automatic Open", "Belt Reversible Formal",
        "Keychain Metal Premium", "Phone Case Transparent", "Earrings Stud Gold Plated",
        "Scarf Wool Winter", "Cap Baseball Adjustable", "Ring Silver Oxidized",
        "Bracelet Leather Braided", "Laptop Bag Messenger", "Travel Bag Trolley",
        "Sling Bag Crossbody", "Tie Silk Formal", "Cufflinks Set Box",
        "Hair Band Elastic Set", "Anklet Silver Traditional",
    ],
    "Groceries": [
        "Basmati Rice 5kg Premium", "Toor Dal 1kg Organic", "Cooking Oil Sunflower 5L",
        "Whole Wheat Atta 10kg", "Sugar White 5kg", "Tea Leaves Assam 500g",
        "Coffee Powder Filter 250g", "Masala Combo Pack 10", "Ghee Pure Cow 1L",
        "Honey Natural Raw 500g", "Oats Rolled 1kg", "Almonds California 500g",
        "Dark Chocolate 72% 100g", "Peanut Butter Crunchy", "Green Tea Bags 100pc",
        "Olive Oil Extra Virgin 1L", "Poha Flattened Rice 1kg", "Jaggery Powder 1kg",
        "Cashew Whole 500g", "Dry Fruits Mix 1kg",
    ],
}


# =============================================================================
# SESSION CONFIGURATION
# =============================================================================

DEVICES: list[str] = ["Mobile", "Desktop", "Tablet"]
DEVICE_WEIGHTS: list[float] = [0.55, 0.35, 0.10]

BROWSERS: list[str] = ["Chrome", "Edge", "Firefox", "Safari"]
BROWSER_WEIGHTS: list[float] = [0.55, 0.20, 0.15, 0.10]

# Session duration range in minutes
MIN_SESSION_DURATION_MINUTES: int = 1
MAX_SESSION_DURATION_MINUTES: int = 180


# =============================================================================
# ORDER CONFIGURATION
# =============================================================================

PAYMENT_METHODS: list[str] = [
    "UPI",
    "Credit Card",
    "Debit Card",
    "Net Banking",
    "COD",
]
PAYMENT_METHOD_WEIGHTS: list[float] = [0.40, 0.20, 0.15, 0.10, 0.15]

PAYMENT_STATUSES: list[str] = ["Paid", "Pending", "Refunded", "Failed"]
PAYMENT_STATUS_WEIGHTS: list[float] = [0.70, 0.12, 0.10, 0.08]

# Order items per order range
MIN_ITEMS_PER_ORDER: int = 1
MAX_ITEMS_PER_ORDER: int = 5


# =============================================================================
# EVENT CONFIGURATION
# =============================================================================

EVENT_TYPES: list[str] = [
    "Login",
    "Search",
    "View Product",
    "Add To Cart",
    "Remove From Cart",
    "Checkout",
    "Purchase",
    "Logout",
]

# User behaviour profiles (probability distributions)
# Browsers: users who only browse (Login -> Search -> View Product -> Logout)
# Cart Abandoners: users who add to cart but don't purchase
# Purchasers: users who complete a purchase

USER_BEHAVIOUR_PROFILES: dict[str, float] = {
    "browser": 0.35,       # 35% of users only browse
    "cart_abandoner": 0.30, # 30% abandon cart
    "purchaser": 0.35,     # 35% complete purchase
}


# =============================================================================
# LOGGING CONFIGURATION
# =============================================================================

LOG_FORMAT: str = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
LOG_DATE_FORMAT: str = "%Y-%m-%d %H:%M:%S"
LOG_LEVEL: str = "INFO"


# =============================================================================
# CSV EXPORT CONFIGURATION
# =============================================================================

CSV_ENCODING: str = "utf-8"
CSV_INDEX: bool = False
CSV_SEPARATOR: str = ","

# Output file names
OUTPUT_FILES: dict[str, str] = {
    "users": "users.csv",
    "products": "products.csv",
    "sessions": "sessions.csv",
    "orders": "orders.csv",
    "order_items": "order_items.csv",
    "events": "events.csv",
}
