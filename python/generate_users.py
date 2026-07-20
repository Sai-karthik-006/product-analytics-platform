"""
User Data Generator Module
============================

Generates realistic Indian user data for the Product Analytics Dashboard.
Produces 10,000 users with authentic Indian names, cities, and demographics.

Author: Product Analytics Team
Version: 1.0.0
"""

import numpy as np
import pandas as pd
from faker import Faker

from config import (
    NUM_USERS,
    RANDOM_SEED,
    INDIAN_CITIES,
    ACQUISITION_CHANNELS,
    GENDERS,
    GENDER_WEIGHTS,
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

# Initialize Faker with Indian locale for realistic names
fake = Faker("en_IN")
Faker.seed(RANDOM_SEED)

# Indian first names for more authentic data
INDIAN_MALE_FIRST_NAMES: list[str] = [
    "Aarav", "Vivaan", "Aditya", "Vihaan", "Arjun", "Sai", "Reyansh", "Ayaan",
    "Krishna", "Ishaan", "Shaurya", "Atharv", "Advik", "Pranav", "Advaith",
    "Aaryan", "Dhruv", "Kabir", "Ritvik", "Anirudh", "Arnav", "Rudra",
    "Daksh", "Rohan", "Rahul", "Amit", "Vijay", "Suresh", "Rajesh", "Mohit",
    "Nikhil", "Siddharth", "Karthik", "Varun", "Gaurav", "Akash", "Deepak",
    "Naveen", "Harish", "Manish", "Vikram", "Ajay", "Prakash", "Ravi",
    "Anand", "Sandeep", "Manoj", "Sachin", "Venkat", "Srikanth",
]

INDIAN_FEMALE_FIRST_NAMES: list[str] = [
    "Aanya", "Diya", "Saanvi", "Ananya", "Aadhya", "Aaradhya", "Myra",
    "Ishita", "Avni", "Priya", "Shreya", "Kavya", "Tanvi", "Sara",
    "Nisha", "Meera", "Pooja", "Neha", "Swati", "Divya", "Ankita",
    "Riya", "Sanya", "Kiara", "Aisha", "Zara", "Isha", "Tara",
    "Sneha", "Pallavi", "Shweta", "Anjali", "Megha", "Kriti", "Jyoti",
    "Lakshmi", "Padma", "Sunita", "Rekha", "Geeta", "Radha", "Suman",
    "Archana", "Bhavna", "Chitra", "Deepika", "Esha", "Falguni",
    "Garima", "Heena",
]

INDIAN_LAST_NAMES: list[str] = [
    "Sharma", "Verma", "Gupta", "Singh", "Kumar", "Patel", "Reddy",
    "Rao", "Nair", "Pillai", "Iyer", "Mukherjee", "Banerjee", "Das",
    "Joshi", "Kulkarni", "Deshmukh", "Patil", "Mehta", "Shah",
    "Bhatia", "Kapoor", "Malhotra", "Chopra", "Agarwal", "Jain",
    "Mishra", "Pandey", "Tiwari", "Dubey", "Chauhan", "Yadav",
    "Saxena", "Srivastava", "Thakur", "Bhatt", "Negi", "Rawat",
    "Rathore", "Rajput", "Menon", "Varma", "Hegde", "Shetty",
    "Naidu", "Choudhury", "Bose", "Sen", "Ghosh", "Chatterjee",
]


def _generate_indian_name(rng: np.random.Generator, gender: str) -> str:
    """
    Generate a realistic Indian full name based on gender.

    Args:
        rng: NumPy random generator.
        gender: Gender string ('Male', 'Female', 'Non-Binary').

    Returns:
        Full name string.
    """
    if gender == "Male":
        first = rng.choice(INDIAN_MALE_FIRST_NAMES)
    elif gender == "Female":
        first = rng.choice(INDIAN_FEMALE_FIRST_NAMES)
    else:
        # Non-Binary: randomly pick from either list
        all_names = INDIAN_MALE_FIRST_NAMES + INDIAN_FEMALE_FIRST_NAMES
        first = rng.choice(all_names)

    last = rng.choice(INDIAN_LAST_NAMES)
    return f"{first} {last}"


def _generate_unique_email(full_name: str, user_idx: int, rng: np.random.Generator) -> str:
    """
    Generate a unique email address based on the user's name.

    Uses a combination of name variations and random suffixes to ensure uniqueness.

    Args:
        full_name: User's full name.
        user_idx: Unique index for the user (ensures uniqueness).
        rng: NumPy random generator.

    Returns:
        Unique email string.
    """
    domains = [
        "gmail.com", "yahoo.co.in", "outlook.com", "hotmail.com",
        "rediffmail.com", "protonmail.com", "icloud.com",
    ]
    domain_weights = [0.45, 0.15, 0.15, 0.10, 0.05, 0.05, 0.05]

    # Normalize name for email
    name_parts = full_name.lower().split()
    first = name_parts[0]
    last = name_parts[1] if len(name_parts) > 1 else ""

    # Create email variations
    patterns = [
        f"{first}.{last}",
        f"{first}{last}",
        f"{first}_{last}",
        f"{first[0]}{last}",
        f"{first}.{last}{rng.integers(1, 99)}",
    ]

    base = rng.choice(patterns)
    # Append unique suffix to guarantee uniqueness
    suffix = f"{user_idx}"
    domain = rng.choice(domains, p=np.array(domain_weights) / sum(domain_weights))

    return f"{base}{suffix}@{domain}"


@timer_decorator
def generate_users() -> pd.DataFrame:
    """
    Generate the complete users dataset.

    Creates 10,000 users with realistic Indian demographics including:
    - Unique user IDs
    - Authentic Indian names
    - Unique email addresses
    - Gender distribution
    - Indian cities
    - Signup dates within the data window
    - Acquisition channels

    Returns:
        DataFrame containing all user records.
    """
    rng = np.random.default_rng(RANDOM_SEED)
    logger.info(f"Generating {NUM_USERS:,} users...")

    # Generate user IDs
    user_ids = generate_unique_ids("USR", NUM_USERS)

    # Generate genders
    genders = weighted_random_choice(rng, GENDERS, GENDER_WEIGHTS, size=NUM_USERS)

    # Generate names based on gender
    full_names = [
        _generate_indian_name(rng, gender) for gender in genders
    ]

    # Generate unique emails
    emails = [
        _generate_unique_email(name, idx, np.random.default_rng(RANDOM_SEED + idx))
        for idx, name in enumerate(full_names, start=1)
    ]

    # Verify email uniqueness (critical constraint)
    if len(set(emails)) != len(emails):
        logger.warning("Duplicate emails detected, applying deduplication...")
        seen = set()
        unique_emails = []
        for i, email in enumerate(emails):
            while email in seen:
                email = f"user{i}_{rng.integers(1000, 9999)}@gmail.com"
            seen.add(email)
            unique_emails.append(email)
        emails = unique_emails

    # Generate cities (weighted towards metros)
    city_weights = [0.15, 0.18, 0.12, 0.16, 0.14, 0.08, 0.04, 0.03, 0.06, 0.04]
    cities = weighted_random_choice(rng, INDIAN_CITIES, city_weights, size=NUM_USERS)

    # Generate signup dates (spread across the year, heavier in early months)
    signup_dates = random_dates_between(
        rng,
        pd.Timestamp(DATA_START_DATE),
        pd.Timestamp(DATA_END_DATE),
        size=NUM_USERS,
    )

    # Generate acquisition channels
    channel_weights = [0.25, 0.20, 0.18, 0.07, 0.15, 0.15]
    channels = weighted_random_choice(
        rng, ACQUISITION_CHANNELS, channel_weights, size=NUM_USERS
    )

    # Assemble DataFrame
    df = pd.DataFrame({
        "user_id": user_ids,
        "full_name": full_names,
        "email": emails,
        "gender": genders,
        "city": cities,
        "signup_date": signup_dates,
        "acquisition_channel": channels,
    })

    # Format signup_date
    df["signup_date"] = pd.to_datetime(df["signup_date"]).dt.strftime("%Y-%m-%d")

    # Validate
    validate_dataframe(
        df,
        ["user_id", "full_name", "email", "gender", "city", "signup_date", "acquisition_channel"],
        "Users",
    )

    # Export to CSV
    filepath = export_to_csv(df, OUTPUT_FILES["users"])
    logger.info(f"Users dataset exported to: {filepath}")

    # Print summary
    print_dataframe_summary(df, "Users")

    return df


if __name__ == "__main__":
    df_users = generate_users()
    print(df_users.head(10))
    print(f"\nTotal users: {len(df_users):,}")
    print(f"Unique emails: {df_users['email'].nunique():,}")
