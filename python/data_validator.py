"""
Data Validation Module
========================

Comprehensive data quality validation for all generated datasets.
Validates integrity constraints, referential relationships, and business rules.

Author: Product Analytics Team
Version: 1.0.0
"""

import sys
from dataclasses import dataclass, field

import pandas as pd
import numpy as np

from config import DATASETS_DIR, OUTPUT_FILES
from utils import setup_logger

logger = setup_logger(__name__)


@dataclass
class ValidationResult:
    """Stores validation results for a single check."""
    check_name: str
    dataset: str
    passed: bool
    message: str
    severity: str = "ERROR"  # ERROR, WARNING, INFO
    violations_count: int = 0


@dataclass
class ValidationReport:
    """Aggregated validation report across all datasets."""
    results: list[ValidationResult] = field(default_factory=list)

    @property
    def total_checks(self) -> int:
        return len(self.results)

    @property
    def passed_checks(self) -> int:
        return sum(1 for r in self.results if r.passed)

    @property
    def failed_checks(self) -> int:
        return sum(1 for r in self.results if not r.passed)

    @property
    def error_count(self) -> int:
        return sum(1 for r in self.results if not r.passed and r.severity == "ERROR")

    @property
    def warning_count(self) -> int:
        return sum(1 for r in self.results if not r.passed and r.severity == "WARNING")

    def add(self, result: ValidationResult) -> None:
        """Add a validation result to the report."""
        self.results.append(result)

    def summary(self) -> str:
        """Generate a formatted validation summary."""
        lines = [
            "\n" + "=" * 70,
            "DATA VALIDATION REPORT",
            "=" * 70,
            f"Total Checks:  {self.total_checks}",
            f"Passed:        {self.passed_checks} ✓",
            f"Failed:        {self.failed_checks} ✗",
            f"  Errors:      {self.error_count}",
            f"  Warnings:    {self.warning_count}",
            "=" * 70,
        ]

        if self.failed_checks > 0:
            lines.append("\nFAILED CHECKS:")
            lines.append("-" * 50)
            for r in self.results:
                if not r.passed:
                    icon = "🔴" if r.severity == "ERROR" else "🟡"
                    lines.append(f"  {icon} [{r.dataset}] {r.check_name}: {r.message}")

        lines.append("\nPASSED CHECKS:")
        lines.append("-" * 50)
        for r in self.results:
            if r.passed:
                lines.append(f"  ✓ [{r.dataset}] {r.check_name}")

        lines.append("=" * 70)
        return "\n".join(lines)


class DataValidator:
    """
    Validates all generated datasets for data quality and integrity.

    Performs checks for:
    - Duplicate primary keys and emails
    - Negative values (prices, stock, quantities)
    - Invalid timestamps (logout before login)
    - Missing foreign key references
    - Null values in required columns
    - Business rule violations
    """

    def __init__(self) -> None:
        """Initialize validator and load datasets."""
        self.report = ValidationReport()
        self.datasets: dict[str, pd.DataFrame] = {}
        self._load_datasets()

    def _load_datasets(self) -> None:
        """Load all CSV datasets from the datasets directory."""
        for name, filename in OUTPUT_FILES.items():
            filepath = DATASETS_DIR / filename
            if filepath.exists():
                self.datasets[name] = pd.read_csv(filepath)
                logger.info(f"Loaded {name}: {len(self.datasets[name]):,} rows")
            else:
                logger.warning(f"Dataset not found: {filepath}")

    def _add_result(
        self,
        check_name: str,
        dataset: str,
        passed: bool,
        message: str,
        severity: str = "ERROR",
        violations_count: int = 0,
    ) -> None:
        """Add a validation result to the report."""
        self.report.add(ValidationResult(
            check_name=check_name,
            dataset=dataset,
            passed=passed,
            message=message,
            severity=severity,
            violations_count=violations_count,
        ))

    # =========================================================================
    # DUPLICATE CHECKS
    # =========================================================================

    def validate_duplicate_emails(self) -> None:
        """Check for duplicate email addresses in users dataset."""
        if "users" not in self.datasets:
            return

        df = self.datasets["users"]
        duplicates = df["email"].duplicated().sum()

        self._add_result(
            check_name="Duplicate Emails",
            dataset="Users",
            passed=duplicates == 0,
            message=f"Found {duplicates} duplicate email(s)" if duplicates > 0
                    else "All emails are unique",
            violations_count=duplicates,
        )

    def validate_duplicate_primary_keys(self) -> None:
        """Check for duplicate primary keys across all datasets."""
        pk_columns = {
            "users": "user_id",
            "products": "product_id",
            "sessions": "session_id",
            "orders": "order_id",
            "order_items": "item_id",
            "events": "event_id",
        }

        for dataset_name, pk_col in pk_columns.items():
            if dataset_name not in self.datasets:
                continue

            df = self.datasets[dataset_name]
            duplicates = df[pk_col].duplicated().sum()

            self._add_result(
                check_name=f"Duplicate Primary Key ({pk_col})",
                dataset=dataset_name.title(),
                passed=duplicates == 0,
                message=f"Found {duplicates} duplicate {pk_col}(s)" if duplicates > 0
                        else f"All {pk_col} values are unique",
                violations_count=duplicates,
            )

    # =========================================================================
    # NEGATIVE VALUE CHECKS
    # =========================================================================

    def validate_negative_prices(self) -> None:
        """Check for negative prices in products dataset."""
        if "products" not in self.datasets:
            return

        df = self.datasets["products"]
        negatives = (df["price"] < 0).sum()

        self._add_result(
            check_name="Negative Prices",
            dataset="Products",
            passed=negatives == 0,
            message=f"Found {negatives} product(s) with negative price" if negatives > 0
                    else "All prices are non-negative",
            violations_count=negatives,
        )

    def validate_negative_stock(self) -> None:
        """Check for negative stock values in products dataset."""
        if "products" not in self.datasets:
            return

        df = self.datasets["products"]
        negatives = (df["stock"] < 0).sum()

        self._add_result(
            check_name="Negative Stock",
            dataset="Products",
            passed=negatives == 0,
            message=f"Found {negatives} product(s) with negative stock" if negatives > 0
                    else "All stock values are non-negative",
            violations_count=negatives,
        )

    def validate_negative_quantities(self) -> None:
        """Check for negative quantities in order_items dataset."""
        if "order_items" not in self.datasets:
            return

        df = self.datasets["order_items"]
        negatives = (df["quantity"] <= 0).sum()

        self._add_result(
            check_name="Invalid Quantities",
            dataset="Order Items",
            passed=negatives == 0,
            message=f"Found {negatives} item(s) with quantity <= 0" if negatives > 0
                    else "All quantities are positive",
            violations_count=negatives,
        )

    def validate_negative_total_amounts(self) -> None:
        """Check for negative total amounts in orders dataset."""
        if "orders" not in self.datasets:
            return

        df = self.datasets["orders"]
        negatives = (df["total_amount"] < 0).sum()

        self._add_result(
            check_name="Negative Total Amounts",
            dataset="Orders",
            passed=negatives == 0,
            message=f"Found {negatives} order(s) with negative total" if negatives > 0
                    else "All order totals are non-negative",
            violations_count=negatives,
        )

    # =========================================================================
    # TIMESTAMP CHECKS
    # =========================================================================

    def validate_session_timestamps(self) -> None:
        """Check that logout_time is always after login_time."""
        if "sessions" not in self.datasets:
            return

        df = self.datasets["sessions"]
        df_check = df.copy()
        df_check["login_time"] = pd.to_datetime(df_check["login_time"])
        df_check["logout_time"] = pd.to_datetime(df_check["logout_time"])

        invalid = (df_check["logout_time"] <= df_check["login_time"]).sum()

        self._add_result(
            check_name="Invalid Session Timestamps",
            dataset="Sessions",
            passed=invalid == 0,
            message=f"Found {invalid} session(s) where logout <= login" if invalid > 0
                    else "All sessions have valid login/logout ordering",
            violations_count=invalid,
        )

    def validate_event_timestamps(self) -> None:
        """Check that event timestamps are valid datetimes."""
        if "events" not in self.datasets:
            return

        df = self.datasets["events"]
        try:
            parsed = pd.to_datetime(df["event_time"], errors="coerce")
            invalid = parsed.isna().sum()
        except Exception:
            invalid = len(df)

        self._add_result(
            check_name="Invalid Event Timestamps",
            dataset="Events",
            passed=invalid == 0,
            message=f"Found {invalid} event(s) with invalid timestamps" if invalid > 0
                    else "All event timestamps are valid",
            violations_count=invalid,
        )

    def validate_order_dates(self) -> None:
        """Check that order dates are valid."""
        if "orders" not in self.datasets:
            return

        df = self.datasets["orders"]
        try:
            parsed = pd.to_datetime(df["order_date"], errors="coerce")
            invalid = parsed.isna().sum()
        except Exception:
            invalid = len(df)

        self._add_result(
            check_name="Invalid Order Dates",
            dataset="Orders",
            passed=invalid == 0,
            message=f"Found {invalid} order(s) with invalid dates" if invalid > 0
                    else "All order dates are valid",
            violations_count=invalid,
        )

    # =========================================================================
    # FOREIGN KEY CHECKS
    # =========================================================================

    def validate_session_user_fk(self) -> None:
        """Check that all session user_ids exist in users dataset."""
        if "sessions" not in self.datasets or "users" not in self.datasets:
            return

        valid_users = set(self.datasets["users"]["user_id"])
        session_users = set(self.datasets["sessions"]["user_id"])
        orphans = session_users - valid_users

        self._add_result(
            check_name="Foreign Key: sessions.user_id -> users.user_id",
            dataset="Sessions",
            passed=len(orphans) == 0,
            message=f"Found {len(orphans)} orphan user_id(s) in sessions" if orphans
                    else "All session user_ids reference valid users",
            violations_count=len(orphans),
        )

    def validate_order_user_fk(self) -> None:
        """Check that all order user_ids exist in users dataset."""
        if "orders" not in self.datasets or "users" not in self.datasets:
            return

        valid_users = set(self.datasets["users"]["user_id"])
        order_users = set(self.datasets["orders"]["user_id"])
        orphans = order_users - valid_users

        self._add_result(
            check_name="Foreign Key: orders.user_id -> users.user_id",
            dataset="Orders",
            passed=len(orphans) == 0,
            message=f"Found {len(orphans)} orphan user_id(s) in orders" if orphans
                    else "All order user_ids reference valid users",
            violations_count=len(orphans),
        )

    def validate_order_items_order_fk(self) -> None:
        """Check that all order_item order_ids exist in orders dataset."""
        if "order_items" not in self.datasets or "orders" not in self.datasets:
            return

        valid_orders = set(self.datasets["orders"]["order_id"])
        item_orders = set(self.datasets["order_items"]["order_id"])
        orphans = item_orders - valid_orders

        self._add_result(
            check_name="Foreign Key: order_items.order_id -> orders.order_id",
            dataset="Order Items",
            passed=len(orphans) == 0,
            message=f"Found {len(orphans)} orphan order_id(s) in order_items" if orphans
                    else "All order_item order_ids reference valid orders",
            violations_count=len(orphans),
        )

    def validate_order_items_product_fk(self) -> None:
        """Check that all order_item product_ids exist in products dataset."""
        if "order_items" not in self.datasets or "products" not in self.datasets:
            return

        valid_products = set(self.datasets["products"]["product_id"])
        item_products = set(self.datasets["order_items"]["product_id"])
        orphans = item_products - valid_products

        self._add_result(
            check_name="Foreign Key: order_items.product_id -> products.product_id",
            dataset="Order Items",
            passed=len(orphans) == 0,
            message=f"Found {len(orphans)} orphan product_id(s) in order_items" if orphans
                    else "All order_item product_ids reference valid products",
            violations_count=len(orphans),
        )

    def validate_event_user_fk(self) -> None:
        """Check that all event user_ids exist in users dataset."""
        if "events" not in self.datasets or "users" not in self.datasets:
            return

        valid_users = set(self.datasets["users"]["user_id"])
        event_users = set(self.datasets["events"]["user_id"])
        orphans = event_users - valid_users

        self._add_result(
            check_name="Foreign Key: events.user_id -> users.user_id",
            dataset="Events",
            passed=len(orphans) == 0,
            message=f"Found {len(orphans)} orphan user_id(s) in events" if orphans
                    else "All event user_ids reference valid users",
            violations_count=len(orphans),
        )

    def validate_event_session_fk(self) -> None:
        """Check that all event session_ids exist in sessions dataset."""
        if "events" not in self.datasets or "sessions" not in self.datasets:
            return

        valid_sessions = set(self.datasets["sessions"]["session_id"])
        event_sessions = set(self.datasets["events"]["session_id"])
        orphans = event_sessions - valid_sessions

        self._add_result(
            check_name="Foreign Key: events.session_id -> sessions.session_id",
            dataset="Events",
            passed=len(orphans) == 0,
            message=f"Found {len(orphans)} orphan session_id(s) in events" if orphans
                    else "All event session_ids reference valid sessions",
            violations_count=len(orphans),
        )

    # =========================================================================
    # NULL VALUE CHECKS
    # =========================================================================

    def validate_null_values(self) -> None:
        """Check for null values in required columns across all datasets."""
        required_columns = {
            "users": ["user_id", "full_name", "email", "gender", "city",
                      "signup_date", "acquisition_channel"],
            "products": ["product_id", "product_name", "category", "price", "stock"],
            "sessions": ["session_id", "user_id", "login_time", "logout_time",
                         "device", "browser"],
            "orders": ["order_id", "user_id", "order_date", "payment_method",
                       "payment_status", "total_amount"],
            "order_items": ["item_id", "order_id", "product_id", "quantity", "unit_price"],
            "events": ["event_id", "user_id", "session_id", "event_name", "event_time"],
        }

        for dataset_name, columns in required_columns.items():
            if dataset_name not in self.datasets:
                continue

            df = self.datasets[dataset_name]
            for col in columns:
                if col not in df.columns:
                    continue

                null_count = df[col].isnull().sum()
                self._add_result(
                    check_name=f"Null Values in {col}",
                    dataset=dataset_name.title(),
                    passed=null_count == 0,
                    message=f"Found {null_count} null value(s) in {col}" if null_count > 0
                            else f"No null values in {col}",
                    severity="ERROR" if null_count > 0 else "INFO",
                    violations_count=null_count,
                )

    # =========================================================================
    # BUSINESS RULE CHECKS
    # =========================================================================

    def validate_price_range(self) -> None:
        """Check that prices fall within the expected range (₹99 - ₹50,000)."""
        if "products" not in self.datasets:
            return

        df = self.datasets["products"]
        out_of_range = ((df["price"] < 99) | (df["price"] > 50000)).sum()

        self._add_result(
            check_name="Price Range (₹99-₹50,000)",
            dataset="Products",
            passed=out_of_range == 0,
            message=f"Found {out_of_range} product(s) outside price range" if out_of_range > 0
                    else "All prices within ₹99-₹50,000 range",
            severity="WARNING",
            violations_count=out_of_range,
        )

    def validate_items_per_order(self) -> None:
        """Check that orders have 1-5 items each."""
        if "order_items" not in self.datasets:
            return

        df = self.datasets["order_items"]
        items_count = df.groupby("order_id").size()
        violations = ((items_count < 1) | (items_count > 5)).sum()

        self._add_result(
            check_name="Items Per Order (1-5)",
            dataset="Order Items",
            passed=violations == 0,
            message=f"Found {violations} order(s) with invalid item count" if violations > 0
                    else "All orders have 1-5 items",
            severity="WARNING",
            violations_count=violations,
        )

    def validate_dataset_sizes(self) -> None:
        """Check that datasets meet expected size requirements."""
        expected_sizes = {
            "users": 10_000,
            "products": 500,
            "sessions": 80_000,
            "orders": 40_000,
            "order_items": 120_000,
            "events": 300_000,
        }

        for dataset_name, expected in expected_sizes.items():
            if dataset_name not in self.datasets:
                self._add_result(
                    check_name=f"Dataset Size ({dataset_name})",
                    dataset=dataset_name.title(),
                    passed=False,
                    message=f"Dataset {dataset_name} not found",
                )
                continue

            actual = len(self.datasets[dataset_name])
            # Allow 5% tolerance for order_items and events due to distribution algorithms
            tolerance = 0.05
            lower = int(expected * (1 - tolerance))
            upper = int(expected * (1 + tolerance))

            passed = lower <= actual <= upper

            self._add_result(
                check_name=f"Dataset Size ({dataset_name})",
                dataset=dataset_name.title(),
                passed=passed,
                message=f"Expected ~{expected:,}, got {actual:,}" if not passed
                        else f"Size OK: {actual:,} rows (expected ~{expected:,})",
                severity="WARNING" if not passed else "INFO",
            )

    # =========================================================================
    # RUN ALL VALIDATIONS
    # =========================================================================

    def run_all_validations(self) -> ValidationReport:
        """
        Execute all validation checks and return the complete report.

        Returns:
            ValidationReport with all check results.
        """
        logger.info("Starting comprehensive data validation...")
        logger.info(f"Datasets loaded: {list(self.datasets.keys())}")

        # Duplicate checks
        self.validate_duplicate_emails()
        self.validate_duplicate_primary_keys()

        # Negative value checks
        self.validate_negative_prices()
        self.validate_negative_stock()
        self.validate_negative_quantities()
        self.validate_negative_total_amounts()

        # Timestamp checks
        self.validate_session_timestamps()
        self.validate_event_timestamps()
        self.validate_order_dates()

        # Foreign key checks
        self.validate_session_user_fk()
        self.validate_order_user_fk()
        self.validate_order_items_order_fk()
        self.validate_order_items_product_fk()
        self.validate_event_user_fk()
        self.validate_event_session_fk()

        # Null value checks
        self.validate_null_values()

        # Business rule checks
        self.validate_price_range()
        self.validate_items_per_order()
        self.validate_dataset_sizes()

        logger.info("Validation complete.")
        return self.report


def validate_datasets() -> ValidationReport:
    """
    Entry point for data validation.

    Loads all datasets and runs comprehensive validation.

    Returns:
        ValidationReport with results.
    """
    validator = DataValidator()
    report = validator.run_all_validations()
    print(report.summary())
    return report


if __name__ == "__main__":
    report = validate_datasets()
    # Exit with error code if critical failures found
    if report.error_count > 0:
        logger.error(f"Validation failed with {report.error_count} error(s)")
        sys.exit(1)
    else:
        logger.info("All validations passed successfully!")
        sys.exit(0)
