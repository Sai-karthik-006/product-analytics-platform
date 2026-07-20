"""
Event Data Generator Module
==============================

Generates realistic user behaviour event data for the Product Analytics Dashboard.
Produces 300,000 events with authentic user journey patterns including:
- Browsers who only look around
- Cart abandoners who add items but never purchase
- Purchasers who complete the full funnel

Author: Product Analytics Team
Version: 1.0.0
"""

import numpy as np
import pandas as pd

from config import (
    NUM_EVENTS,
    NUM_USERS,
    NUM_SESSIONS,
    RANDOM_SEED,
    EVENT_TYPES,
    USER_BEHAVIOUR_PROFILES,
    DATA_START_DATE,
    DATA_END_DATE,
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


# =============================================================================
# USER JOURNEY TEMPLATES
# =============================================================================

# Define event sequences for each user behaviour profile
JOURNEY_TEMPLATES: dict[str, list[list[str]]] = {
    "browser": [
        ["Login", "Search", "View Product", "Logout"],
        ["Login", "Search", "View Product", "View Product", "Logout"],
        ["Login", "View Product", "Logout"],
        ["Login", "Search", "Search", "View Product", "Logout"],
        ["Login", "Search", "View Product", "View Product", "View Product", "Logout"],
    ],
    "cart_abandoner": [
        ["Login", "Search", "View Product", "Add To Cart", "Logout"],
        ["Login", "Search", "View Product", "Add To Cart", "Remove From Cart", "Logout"],
        ["Login", "View Product", "Add To Cart", "Add To Cart", "Logout"],
        ["Login", "Search", "View Product", "Add To Cart", "View Product", "Add To Cart", "Logout"],
        ["Login", "Search", "View Product", "Add To Cart", "Checkout", "Logout"],
    ],
    "purchaser": [
        ["Login", "Search", "View Product", "Add To Cart", "Checkout", "Purchase", "Logout"],
        ["Login", "View Product", "Add To Cart", "Checkout", "Purchase", "Logout"],
        ["Login", "Search", "View Product", "View Product", "Add To Cart", "Checkout", "Purchase", "Logout"],
        ["Login", "Search", "View Product", "Add To Cart", "Add To Cart", "Checkout", "Purchase", "Logout"],
        ["Login", "View Product", "Add To Cart", "View Product", "Add To Cart", "Checkout", "Purchase", "Logout"],
    ],
}


def _assign_behaviour_profiles(
    rng: np.random.Generator,
    num_users: int,
) -> dict[int, str]:
    """
    Assign a behaviour profile to each user.

    Args:
        rng: NumPy random generator.
        num_users: Number of users to assign profiles to.

    Returns:
        Dictionary mapping user index to behaviour profile name.
    """
    profiles = list(USER_BEHAVIOUR_PROFILES.keys())
    weights = list(USER_BEHAVIOUR_PROFILES.values())
    probabilities = np.array(weights) / sum(weights)

    assignments = rng.choice(profiles, size=num_users, p=probabilities)
    return {i: profile for i, profile in enumerate(assignments)}


def _generate_event_timestamps(
    rng: np.random.Generator,
    session_start: pd.Timestamp,
    num_events: int,
) -> list[pd.Timestamp]:
    """
    Generate sequential event timestamps within a session.

    Events are spaced 5-120 seconds apart to simulate realistic browsing.

    Args:
        rng: NumPy random generator.
        session_start: Start time of the session.
        num_events: Number of events in this session.

    Returns:
        List of sequential timestamps.
    """
    timestamps = [session_start]
    current = session_start

    for _ in range(num_events - 1):
        # Time between events: 5-120 seconds (log-normal for realism)
        gap_seconds = int(rng.lognormal(mean=3.0, sigma=0.7))
        gap_seconds = max(5, min(gap_seconds, 120))
        current = current + pd.Timedelta(seconds=gap_seconds)
        timestamps.append(current)

    return timestamps


@timer_decorator
def generate_events(
    users_df: pd.DataFrame | None = None,
    sessions_df: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """
    Generate the complete events dataset.

    Creates 300,000 events with realistic user behaviour patterns:
    - ~35% of users are browsers (only search and view)
    - ~30% are cart abandoners (add to cart but don't purchase)
    - ~35% are purchasers (complete the full funnel)

    Each event includes:
    - Unique event IDs
    - User and session references
    - Event name from the defined event types
    - Timestamps following session boundaries

    Args:
        users_df: Optional users DataFrame for user_id reference.
        sessions_df: Optional sessions DataFrame for session_id reference.

    Returns:
        DataFrame containing all event records.
    """
    rng = np.random.default_rng(RANDOM_SEED + 4)
    logger.info(f"Generating {NUM_EVENTS:,} events with realistic behaviour patterns...")

    # Get user and session IDs
    if users_df is not None:
        user_id_pool = users_df["user_id"].values
        num_users = len(user_id_pool)
    else:
        user_id_pool = np.array(generate_unique_ids("USR", NUM_USERS))
        num_users = NUM_USERS

    if sessions_df is not None:
        session_id_pool = sessions_df["session_id"].values
        session_user_map = sessions_df.set_index("session_id")["user_id"].to_dict()
        session_login_times = sessions_df.set_index("session_id")["login_time"].to_dict()
    else:
        session_id_pool = np.array(generate_unique_ids("SES", NUM_SESSIONS))
        session_user_map = None
        session_login_times = None

    # Assign behaviour profiles to users
    user_profiles = _assign_behaviour_profiles(rng, num_users)

    # Generate events by simulating user journeys
    all_event_ids: list[str] = []
    all_user_ids: list[str] = []
    all_session_ids: list[str] = []
    all_event_names: list[str] = []
    all_event_times: list[str] = []

    event_counter = 1
    target_events = NUM_EVENTS

    # Distribute events across sessions
    # Average ~3.75 events per session (300,000 / 80,000)
    session_indices = np.arange(len(session_id_pool))
    rng.shuffle(session_indices)

    session_idx_pointer = 0
    events_generated = 0

    while events_generated < target_events:
        # Pick a session
        if session_idx_pointer >= len(session_indices):
            session_idx_pointer = 0
            rng.shuffle(session_indices)

        s_idx = session_indices[session_idx_pointer]
        session_idx_pointer += 1

        session_id = session_id_pool[s_idx]

        # Get user for this session
        if session_user_map is not None:
            user_id = session_user_map[session_id]
            # Find user index for profile lookup
            user_idx_arr = np.where(user_id_pool == user_id)[0]
            user_idx = user_idx_arr[0] if len(user_idx_arr) > 0 else 0
        else:
            user_idx = rng.integers(0, num_users)
            user_id = user_id_pool[user_idx]

        # Get user's behaviour profile
        profile = user_profiles.get(user_idx, "browser")

        # Select a journey template for this profile
        templates = JOURNEY_TEMPLATES[profile]
        template_idx = rng.integers(0, len(templates))
        journey = list(templates[template_idx])

        # Limit remaining events
        if events_generated + len(journey) > target_events:
            journey = journey[: target_events - events_generated]

        if not journey:
            break

        # Generate timestamps for this journey
        if session_login_times is not None and session_id in session_login_times:
            login_str = session_login_times[session_id]
            session_start = pd.Timestamp(login_str)
        else:
            session_start = pd.Timestamp(DATA_START_DATE) + pd.Timedelta(
                seconds=int(rng.integers(0, 365 * 24 * 3600))
            )

        timestamps = _generate_event_timestamps(rng, session_start, len(journey))

        # Record events
        for event_name, event_time in zip(journey, timestamps):
            all_event_ids.append(f"EVT{str(event_counter).zfill(7)}")
            all_user_ids.append(user_id)
            all_session_ids.append(session_id)
            all_event_names.append(event_name)
            all_event_times.append(event_time.strftime("%Y-%m-%d %H:%M:%S"))
            event_counter += 1
            events_generated += 1

    # Assemble DataFrame
    df = pd.DataFrame({
        "event_id": all_event_ids[:target_events],
        "user_id": all_user_ids[:target_events],
        "session_id": all_session_ids[:target_events],
        "event_name": all_event_names[:target_events],
        "event_time": all_event_times[:target_events],
    })

    # Validate
    validate_dataframe(
        df,
        ["event_id", "user_id", "session_id", "event_name", "event_time"],
        "Events",
    )

    # Export to CSV
    filepath = export_to_csv(df, OUTPUT_FILES["events"])
    logger.info(f"Events dataset exported to: {filepath}")

    # Print summary
    print_dataframe_summary(df, "Events")

    # Log behaviour distribution
    event_counts = df["event_name"].value_counts()
    logger.info(f"Event type distribution:\n{event_counts.to_string()}")

    # Log funnel metrics
    total_logins = (df["event_name"] == "Login").sum()
    total_purchases = (df["event_name"] == "Purchase").sum()
    total_cart_adds = (df["event_name"] == "Add To Cart").sum()
    total_checkouts = (df["event_name"] == "Checkout").sum()

    logger.info(f"Funnel Summary:")
    logger.info(f"  Logins: {total_logins:,}")
    logger.info(f"  Add To Cart: {total_cart_adds:,}")
    logger.info(f"  Checkouts: {total_checkouts:,}")
    logger.info(f"  Purchases: {total_purchases:,}")
    if total_logins > 0:
        logger.info(f"  Conversion Rate: {total_purchases / total_logins * 100:.2f}%")

    return df


if __name__ == "__main__":
    df_events = generate_events()
    print(df_events.head(20))
    print(f"\nTotal events: {len(df_events):,}")
    print(f"\nEvent distribution:\n{df_events['event_name'].value_counts()}")
