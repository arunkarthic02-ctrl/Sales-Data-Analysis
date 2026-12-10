"""Data cleaning, type coercion, anomaly detection, and summary reporting."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd


DATE_COLUMNS: tuple[str, ...] = ("Order Date", "Ship Date")
NUMERIC_COLUMNS: tuple[str, ...] = ("Sales", "Profit", "Discount", "Quantity")
CATEGORICAL_COLUMNS: tuple[str, ...] = (
    "Ship Mode",
    "Customer ID",
    "Customer Name",
    "Segment",
    "Country",
    "City",
    "State",
    "Region",
    "Category",
    "Sub-Category",
    "Product Name",
    "Product ID",
)


@dataclass
class CleaningReport:
    """Before-and-after summary of the data cleaning pipeline."""

    rows_before: int
    rows_after: int
    columns_before: int
    columns_after: int
    duplicates_detected: int
    duplicates_removed: int
    missing_before: dict[str, int]
    missing_after: dict[str, int]
    total_missing_before: int
    total_missing_after: int
    dtypes_before: dict[str, str]
    dtypes_after: dict[str, str]
    invalid_records_summary: dict[str, int]
    invalid_records_sample: pd.DataFrame = field(default_factory=pd.DataFrame)
    actions_taken: list[str] = field(default_factory=list)


def _coerce_numeric_series(series: pd.Series) -> pd.Series:
    """Convert numeric or currency/percent-formatted strings into float values."""
    if pd.api.types.is_numeric_dtype(series):
        return pd.to_numeric(series, errors="coerce")

    cleaned = (
        series.astype(str)
        .str.strip()
        .replace({"": np.nan, "nan": np.nan, "None": np.nan, "null": np.nan, "N/A": np.nan})
        .str.replace(r"[$,%\s]", "", regex=True)
    )
    return pd.to_numeric(cleaned, errors="coerce")


def _coerce_datetime_series(series: pd.Series) -> pd.Series:
    """Parse date strings or timestamps into pandas datetime64[ns]."""
    if pd.api.types.is_datetime64_any_dtype(series):
        return series
    return pd.to_datetime(series, errors="coerce", format="mixed")


def detect_invalid_records(df: pd.DataFrame) -> tuple[dict[str, int], pd.DataFrame]:
    """Identify anomalous or invalid records without silently deleting valid business data."""
    checks: dict[str, pd.Series] = {}

    if "Order Date" in df.columns:
        checks["Missing/Invalid Order Date"] = df["Order Date"].isna()
    if "Ship Date" in df.columns:
        checks["Missing/Invalid Ship Date"] = df["Ship Date"].isna()
    if "Order Date" in df.columns and "Ship Date" in df.columns:
        checks["Ship Date Earlier Than Order Date"] = (
            df["Order Date"].notna()
            & df["Ship Date"].notna()
            & (df["Ship Date"] < df["Order Date"])
        )
    if "Sales" in df.columns:
        checks["Non-Positive Sales (<= 0)"] = df["Sales"].notna() & (df["Sales"] <= 0)
        checks["Missing/Invalid Sales"] = df["Sales"].isna()
    if "Quantity" in df.columns:
        checks["Non-Positive Quantity (<= 0)"] = df["Quantity"].notna() & (df["Quantity"] <= 0)
        checks["Missing/Invalid Quantity"] = df["Quantity"].isna()
    if "Discount" in df.columns:
        checks["Discount Out of Range (<0 or >1)"] = (
            df["Discount"].notna() & ((df["Discount"] < 0) | (df["Discount"] > 1))
        )
    if "Profit" in df.columns:
        checks["Missing/Invalid Profit"] = df["Profit"].isna()

    summary = {label: int(mask.sum()) for label, mask in checks.items()}

    if not checks:
        return summary, pd.DataFrame()

    any_invalid = pd.Series(False, index=df.index)
    issue_labels = pd.Series("", index=df.index, dtype="object")
    for label, mask in checks.items():
        any_invalid = any_invalid | mask
        issue_labels = np.where(
            mask,
            np.where(issue_labels == "", label, issue_labels + "; " + label),
            issue_labels,
        )

    flagged_df = df.loc[any_invalid].copy()
    if not flagged_df.empty:
        flagged_df.insert(0, "Validation Issue", issue_labels[any_invalid])

    return summary, flagged_df


def clean_sales_data(raw_df: pd.DataFrame) -> tuple[pd.DataFrame, CleaningReport]:
    """Clean Superstore sales data and produce a detailed before-and-after report."""
    df = raw_df.copy()
    actions: list[str] = []

    rows_before = int(len(df))
    columns_before = int(len(df.columns))
    missing_before_series = df.isna().sum()
    missing_before = {col: int(cnt) for col, cnt in missing_before_series.items() if cnt > 0}
    total_missing_before = int(missing_before_series.sum())
    dtypes_before = {col: str(dtype) for col, dtype in df.dtypes.items()}

    # 1. Strip whitespace in object/string columns before duplicate detection
    for col in df.select_dtypes(include=["object", "string"]).columns:
        df[col] = df[col].apply(lambda v: v.strip() if isinstance(v, str) else v)
        df[col] = df[col].replace({"": np.nan})

    # 2. Detect and remove exact duplicate rows
    duplicates_detected = int(df.duplicated().sum())
    if duplicates_detected > 0:
        df = df.drop_duplicates(keep="first").reset_index(drop=True)
        actions.append(f"Removed {duplicates_detected} exact duplicate row(s).")
    else:
        actions.append("No exact duplicate rows detected.")

    # 3. Convert date columns to datetime
    for date_col in DATE_COLUMNS:
        if date_col in df.columns:
            df[date_col] = _coerce_datetime_series(df[date_col])
    actions.append("Converted 'Order Date' and 'Ship Date' to datetime64 format.")

    # 4. Convert numeric columns
    for num_col in NUMERIC_COLUMNS:
        if num_col in df.columns:
            df[num_col] = _coerce_numeric_series(df[num_col])
    actions.append("Converted 'Sales', 'Profit', 'Discount', and 'Quantity' to numeric types.")

    # 5. Handle missing values carefully without dropping useful records unnecessarily
    for cat_col in CATEGORICAL_COLUMNS:
        if cat_col in df.columns:
            missing_cnt = int(df[cat_col].isna().sum())
            if missing_cnt > 0:
                df[cat_col] = df[cat_col].fillna("Unknown")
                actions.append(f"Filled {missing_cnt} missing value(s) in '{cat_col}' with 'Unknown'.")

    if "Order ID" in df.columns:
        missing_order_ids = int(df["Order ID"].isna().sum())
        if missing_order_ids > 0:
            df["Order ID"] = df["Order ID"].fillna("UNKNOWN-ORDER")
            actions.append(f"Filled {missing_order_ids} missing 'Order ID' value(s) with 'UNKNOWN-ORDER'.")

    if "Discount" in df.columns:
        missing_disc = int(df["Discount"].isna().sum())
        if missing_disc > 0:
            df["Discount"] = df["Discount"].fillna(0.0)
            actions.append(f"Filled {missing_disc} missing 'Discount' value(s) with 0.0.")

    if "Quantity" in df.columns:
        missing_qty = int(df["Quantity"].isna().sum())
        if missing_qty > 0:
            median_qty = float(df["Quantity"].median()) if df["Quantity"].notna().any() else 1.0
            df["Quantity"] = df["Quantity"].fillna(median_qty)
            actions.append(
                f"Imputed {missing_qty} missing 'Quantity' value(s) with median ({median_qty:g})."
            )

    # Drop only records where core analytical fields (Order Date, Sales, Profit) are completely unusable
    critical_cols = [c for c in ("Order Date", "Sales", "Profit") if c in df.columns]
    unusable_mask = df[critical_cols].isna().any(axis=1)
    unusable_count = int(unusable_mask.sum())
    if unusable_count > 0:
        df = df.loc[~unusable_mask].reset_index(drop=True)
        actions.append(
            f"Dropped {unusable_count} unrecoverable row(s) missing 'Order Date', 'Sales', or 'Profit'."
        )

    # Ensure Quantity is integer-like where safe
    if "Quantity" in df.columns and df["Quantity"].notna().all():
        if np.allclose(df["Quantity"], np.round(df["Quantity"])):
            df["Quantity"] = df["Quantity"].round().astype("int64")

    # Fill any remaining optional metadata NaNs (e.g., Postal Code) cleanly if needed, keep numeric NaNs visible
    if "Postal Code" in df.columns:
        df["Postal Code"] = df["Postal Code"].astype("string").fillna("Unknown")

    # 6. Identify invalid/anomalous records after type conversion
    invalid_summary, invalid_sample = detect_invalid_records(df)

    # 7. Derive standard time and margin helper columns for downstream analysis
    if "Order Date" in df.columns:
        df["Order Year"] = df["Order Date"].dt.year.astype("int64")
        df["Order Month"] = df["Order Date"].dt.month.astype("int64")
        df["Order Month Name"] = df["Order Date"].dt.strftime("%b")
        df["Order Year-Month"] = df["Order Date"].dt.strftime("%Y-%m")
        df["Order Quarter"] = "Q" + df["Order Date"].dt.quarter.astype(str)

    if "Order Date" in df.columns and "Ship Date" in df.columns:
        df["Shipping Days"] = (df["Ship Date"] - df["Order Date"]).dt.days

    if "Sales" in df.columns and "Profit" in df.columns:
        df["Profit Margin (%)"] = np.where(
            df["Sales"] != 0,
            (df["Profit"] / df["Sales"]) * 100.0,
            0.0,
        )

    actions.append("Added derived analytical fields: Order Year, Order Year-Month, Order Quarter, Shipping Days, Profit Margin (%).")

    # Build after-cleaning summary (for original columns + derived columns)
    missing_after_series = df.isna().sum()
    missing_after = {col: int(cnt) for col, cnt in missing_after_series.items() if cnt > 0}
    total_missing_after = int(missing_after_series.sum())
    dtypes_after = {col: str(dtype) for col, dtype in df.dtypes.items()}

    report = CleaningReport(
        rows_before=rows_before,
        rows_after=int(len(df)),
        columns_before=columns_before,
        columns_after=int(len(df.columns)),
        duplicates_detected=duplicates_detected,
        duplicates_removed=duplicates_detected,
        missing_before=missing_before,
        missing_after=missing_after,
        total_missing_before=total_missing_before,
        total_missing_after=total_missing_after,
        dtypes_before=dtypes_before,
        dtypes_after=dtypes_after,
        invalid_records_summary=invalid_summary,
        invalid_records_sample=invalid_sample,
        actions_taken=actions,
    )
    return df, report


def cleaning_summary_table(report: CleaningReport) -> pd.DataFrame:
    """Convert a CleaningReport into a concise before-vs-after comparison table."""
    rows: list[dict[str, Any]] = [
        {"Metric": "Total Rows", "Before Cleaning": report.rows_before, "After Cleaning": report.rows_after},
        {"Metric": "Total Columns", "Before Cleaning": report.columns_before, "After Cleaning": report.columns_after},
        {"Metric": "Exact Duplicate Rows", "Before Cleaning": report.duplicates_detected, "After Cleaning": 0},
        {"Metric": "Total Missing Values", "Before Cleaning": report.total_missing_before, "After Cleaning": report.total_missing_after},
    ]
    return pd.DataFrame(rows)
