"""
Session Data Generator Module
===============================

Generates realistic user session data for the Product Analytics Dashboard.
Produces 80,000 sessions with device/browser information and realistic timing.

Author: Product Analytics Team
Version: 1.0.0
"""

import numpy as np
import pandas as pd

from config import (
    NUM_SESSIONS,
    NUM_USERS,
    RANDOM_SEED,
    DEVICES,
    DEVICE_WEIGHTS,
    BROWSERS,
    BROWSER_WEIGHTS,
    MIN_SESSION_DURATION_MINUTES,
    MAX_SESSION_DURATION_MINUTES,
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


def _generate_session_duration(rng: np.random.Generator, size: int) -> np.ndarray:
    """
    Generate realistic session durations using a log-normal distribution.

    Most sessions are short (1-15 minutes), fewer are long (30+ minutes).
    This mirrors real user behaviour on e-commerce platforms.

    Args:
        rng: NumPy random generator.
        size: Number of durations to generate.

    Returns:
        Array of session durations in minutes.
    """
    # Log-normal distribution: median ~10 minutes, right-skewed
    durations = rng.lognormal(mean=2.3, sigma=0.8, size=size)
    durations = np.clip(
        durations,
        MIN_SESSION_DURATION_MINUTES,
        MAX_SESSION_DURATION_MINUTES,
    )
    return durations.astype(int)


def _assign_users_to_sessions(
    rng: np.random.Generator,
    num_users: int,
    num_sessions: int,
) -> np.ndarray:
    """
    Assign user IDs to sessions with realistic distribution.

    Power users have more sessions than casual users (Pareto distribution).
    Ensures every user has at least 1 session, with some users having many.

    Args:
        rng: NumPy random generator.
        num_users: Total number of users.
        num_sessions: Total number of sessions to assign.

    Returns:
        Array of user indices (0-based).
    """
    # Use a Pareto-like distribution: 20% of users generate 60% of sessions
    # Step 1: Ensure every user has at least 1 session
    base_sessions = np.arange(num_users)

    # Step 2: Distribute remaining sessions with power-law
    remaining = num_sessions - num_users
    # Zipf-like distribution favoring lower user indices (more active users)
    weights = 1.0 / (np.arange(1, num_users + 1) ** 0.5)
    weights = weights / weights.sum()

    extra_sessions = rng.choice(num_users, size=remaining, p=weights)

    # Combine and shuffle
    all_user_indices = np.concatenate([base_sessions, extra_sessions])
    rng.shuffle(all_user_indices)

    return all_user_indices


@timer_decorator
def generate_sessions(users_df: pd.DataFrame | None = None) -> pd.DataFrame:
    """
    Generate the complete sessions dataset.

    Creates 80,000 sessions with:
    - Unique session IDs
    - User IDs (each user has multiple sessions)
    - Login/logout timestamps (logout always after login)
    - Device type (Mobile, Desktop, Tablet)
    - Browser (Chrome, Edge, Firefox, Safari)

    Args:
        users_df: Optional users DataFrame for user_id reference.
                  If None, generates user IDs from config.

    Returns:
        DataFrame containing all session records.
    """
    rng = np.random.default_rng(RANDOM_SEED + 2)
    logger.info(f"Generating {NUM_SESSIONS:,} sessions...")

    # Generate session IDs
    session_ids = generate_unique_ids("SES", NUM_SESSIONS)

    # Get user IDs
    if users_df is not None:
        user_id_pool = users_df["user_id"].values
        num_users = len(user_id_pool)
    else:
        user_id_pool = np.array(generate_unique_ids("USR", NUM_USERS))
        num_users = NUM_USERS

    # Assign users to sessions (power-law distribution)
    user_indices = _assign_users_to_sessions(rng, num_users, NUM_SESSIONS)
    user_ids = user_id_pool[user_indices]

    # Generate login times (distributed across the year)
    login_times = random_dates_between(
        rng,
        pd.Timestamp(DATA_START_DATE),
        pd.Timestamp(DATA_END_DATE),
        size=NUM_SESSIONS,
    )

    # Generate session durations
    durations = _generate_session_duration(rng, NUM_SESSIONS)

    # Calculate logout times (login + duration)
    logout_times = login_times + pd.to_timedelta(durations, unit="m")

    # Generate devices
    devices = weighted_random_choice(rng, DEVICES, DEVICE_WEIGHTS, size=NUM_SESSIONS)

    # Generate browsers (with device-browser correlation)
    # Safari more likely on Mobile (Apple devices), Edge on Desktop
    browsers = np.empty(NUM_SESSIONS, dtype=object)
    for i in range(NUM_SESSIONS):
        if devices[i] == "Mobile":
            browser_w = [0.50, 0.10, 0.10, 0.30]  # Safari higher on mobile
        elif devices[i] == "Desktop":
            browser_w = [0.55, 0.25, 0.18, 0.02]  # Edge/Firefox higher on desktop
        else:  # Tablet
            browser_w = [0.50, 0.15, 0.10, 0.25]  # Mix for tablet
        browsers[i] = rng.choice(BROWSERS, p=np.array(browser_w) / sum(browser_w))

    # Assemble DataFrame
    df = pd.DataFrame({
        "session_id": session_ids,
        "user_id": user_ids,
        "login_time": login_times,
        "logout_time": logout_times,
        "device": devices,
        "browser": browsers,
    })

    # Format timestamps
    df["login_time"] = df["login_time"].dt.strftime("%Y-%m-%d %H:%M:%S")
    df["logout_time"] = df["logout_time"].dt.strftime("%Y-%m-%d %H:%M:%S")

    # Validate
    validate_dataframe(
        df,
        ["session_id", "user_id", "login_time", "logout_time", "device", "browser"],
        "Sessions",
    )

    # Export to CSV
    filepath = export_to_csv(df, OUTPUT_FILES["sessions"])
    logger.info(f"Sessions dataset exported to: {filepath}")

    # Print summary
    print_dataframe_summary(df, "Sessions")
    logger.info(f"Sessions per user stats: min={NUM_SESSIONS // NUM_USERS}, "
                f"avg={NUM_SESSIONS / NUM_USERS:.1f}")

    return df


if __name__ == "__main__":
    df_sessions = generate_sessions()
    print(df_sessions.head(10))
    print(f"\nTotal sessions: {len(df_sessions):,}")
    print(f"Unique users with sessions: {df_sessions['user_id'].nunique():,}")
    print(f"\nDevice distribution:\n{df_sessions['device'].value_counts()}")
    print(f"\nBrowser distribution:\n{df_sessions['browser'].value_counts()}")
