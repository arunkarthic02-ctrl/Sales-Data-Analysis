"""Dataset loading, encoding handling, and schema validation utilities."""

from __future__ import annotations

import io
from dataclasses import dataclass, field
from pathlib import Path
from typing import BinaryIO

import numpy as np
import pandas as pd

# Default dataset path relative to project root
DEFAULT_DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DEFAULT_DATASET_FILENAME = "Sample - Superstore.csv"
DEFAULT_DATASET_PATH = DEFAULT_DATA_DIR / DEFAULT_DATASET_FILENAME

# Core columns required across EDA, filters, and dashboard views
REQUIRED_COLUMNS: tuple[str, ...] = (
    "Order ID",
    "Order Date",
    "Ship Date",
    "Ship Mode",
    "Customer ID",
    "Customer Name",
    "Segment",
    "State",
    "Region",
    "Category",
    "Sub-Category",
    "Product Name",
    "Sales",
    "Quantity",
    "Discount",
    "Profit",
)

OPTIONAL_COLUMNS: tuple[str, ...] = (
    "Row ID",
    "Country",
    "City",
    "Postal Code",
    "Product ID",
)

COMMON_ENCODINGS: tuple[str, ...] = (
    "utf-8",
    "utf-8-sig",
    "cp1252",
    "latin1",
    "iso-8859-1",
)


class DatasetLoadError(Exception):
    """Raised when a dataset cannot be read or fails structural validation."""


@dataclass
class LoadResult:
    """Container for a loaded dataset and its loading metadata."""

    dataframe: pd.DataFrame
    source_label: str
    encoding_used: str
    is_demo: bool = False
    missing_optional_columns: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def default_dataset_exists(data_path: Path | str = DEFAULT_DATASET_PATH) -> bool:
    """Return True if the expected default CSV file exists and is a regular file."""
    path = Path(data_path)
    return path.exists() and path.is_file()


def get_missing_dataset_instructions(data_path: Path | str = DEFAULT_DATASET_PATH) -> str:
    """Return clear instructions for placing the real Sample Superstore CSV file."""
    path = Path(data_path)
    return (
        f"Expected dataset file was not found at:\n"
        f"  {path}\n\n"
        f"How to provide the dataset:\n"
        f"1. Download the 'Sample - Superstore.csv' dataset (e.g., from Kaggle or Tableau).\n"
        f"2. Place it inside the project's `data/` folder as:\n"
        f"   {path.name}\n"
        f"3. Or upload any compatible Superstore CSV directly using the sidebar uploader.\n"
        f"4. Optionally, click 'Load Demo Dataset (Synthetic)' in the sidebar to explore the UI."
    )


def _normalize_column_names(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Strip whitespace and align case-insensitive matches to canonical Superstore names."""
    df = df.copy()
    warnings: list[str] = []
    original_cols = list(df.columns)
    stripped_cols = [str(col).strip() for col in original_cols]

    canonical_map = {col.lower(): col for col in (*REQUIRED_COLUMNS, *OPTIONAL_COLUMNS)}
    renamed_cols: list[str] = []
    for col in stripped_cols:
        canonical = canonical_map.get(col.lower())
        renamed_cols.append(canonical if canonical else col)

    if renamed_cols != original_cols:
        warnings.append("Normalized column header whitespace/casing to match standard Superstore schema.")

    if len(set(renamed_cols)) != len(renamed_cols):
        raise DatasetLoadError("Duplicate column names detected after normalizing headers.")

    df.columns = renamed_cols
    return df, warnings


def validate_required_columns(df: pd.DataFrame) -> list[str]:
    """Validate that all required columns exist; return list of missing optional columns."""
    if df.empty and len(df.columns) == 0:
        raise DatasetLoadError("The CSV file contains no columns or data.")

    present = set(df.columns)
    missing_required = [col for col in REQUIRED_COLUMNS if col not in present]
    if missing_required:
        raise DatasetLoadError(
            "Dataset is missing required columns: " + ", ".join(missing_required)
        )

    if len(df) == 0:
        raise DatasetLoadError("The dataset header is valid, but it contains 0 rows.")

    return [col for col in OPTIONAL_COLUMNS if col not in present]


def _read_csv_with_fallback(raw_bytes: bytes) -> tuple[pd.DataFrame, str]:
    """Attempt to decode and parse CSV bytes across common encodings."""
    if not raw_bytes or not raw_bytes.strip():
        raise DatasetLoadError("The provided CSV file is empty.")

    last_decode_error: Exception | None = None
    for encoding in COMMON_ENCODINGS:
        try:
            text = raw_bytes.decode(encoding)
        except UnicodeDecodeError as exc:
            last_decode_error = exc
            continue

        try:
            df = pd.read_csv(io.StringIO(text))
            return df, encoding
        except pd.errors.EmptyDataError as exc:
            raise DatasetLoadError("The CSV file has no parseable rows or headers.") from exc
        except pd.errors.ParserError as exc:
            raise DatasetLoadError(f"Malformed CSV structure: {exc}") from exc
        except Exception as exc:
            raise DatasetLoadError(f"Unexpected error while parsing CSV: {exc}") from exc

    raise DatasetLoadError(
        f"Unable to decode CSV using supported encodings ({', '.join(COMMON_ENCODINGS)}): {last_decode_error}"
    )


def load_csv_from_path(file_path: Path | str = DEFAULT_DATASET_PATH) -> LoadResult:
    """Load and validate a CSV dataset from a filesystem path."""
    path = Path(file_path)
    if not path.exists() or not path.is_file():
        raise DatasetLoadError(get_missing_dataset_instructions(path))

    try:
        raw_bytes = path.read_bytes()
    except OSError as exc:
        raise DatasetLoadError(f"Could not read file '{path}': {exc}") from exc

    df, encoding = _read_csv_with_fallback(raw_bytes)
    df, warnings = _normalize_column_names(df)
    missing_optional = validate_required_columns(df)

    return LoadResult(
        dataframe=df,
        source_label=str(path.name),
        encoding_used=encoding,
        is_demo=False,
        missing_optional_columns=missing_optional,
        warnings=warnings,
    )


def load_csv_from_upload(uploaded_file: BinaryIO, filename: str = "uploaded.csv") -> LoadResult:
    """Load and validate a CSV dataset from an uploaded file-like object."""
    try:
        if hasattr(uploaded_file, "seek"):
            uploaded_file.seek(0)
        raw_data = uploaded_file.read()
    except Exception as exc:
        raise DatasetLoadError(f"Failed to read uploaded file '{filename}': {exc}") from exc

    if isinstance(raw_data, str):
        raw_bytes = raw_data.encode("utf-8")
    else:
        raw_bytes = bytes(raw_data)

    df, encoding = _read_csv_with_fallback(raw_bytes)
    df, warnings = _normalize_column_names(df)
    missing_optional = validate_required_columns(df)

    return LoadResult(
        dataframe=df,
        source_label=filename,
        encoding_used=encoding,
        is_demo=False,
        missing_optional_columns=missing_optional,
        warnings=warnings,
    )


def create_demo_dataset(num_rows: int = 360, seed: int = 42) -> LoadResult:
    """Create a clearly labelled synthetic Superstore-compatible dataset for UI demonstration."""
    rng = np.random.default_rng(seed)

    categories = {
        "Technology": ["Phones", "Accessories", "Machines", "Copiers"],
        "Furniture": ["Chairs", "Tables", "Bookcases", "Furnishings"],
        "Office Supplies": ["Binders", "Paper", "Storage", "Appliances"],
    }
    products_by_sub = {
        "Phones": ["SmartLink Pro Phone", "ClearVoice Handset", "Nova X5 Mobile"],
        "Accessories": ["Ergo Wireless Mouse", "USB-C Dock Hub", "Mechanical Keypad"],
        "Machines": ["LaserJet MultiPrint", "Thermal Label Printer"],
        "Copiers": ["OfficeCopier 4000", "Duplex Scanner Copier"],
        "Chairs": ["ErgoMesh Task Chair", "Executive Leather Swivel"],
        "Tables": ["Conference Oak Table", "Adjustable Standing Desk"],
        "Bookcases": ["5-Tier Steel Bookcase", "Modular Pine Shelf"],
        "Furnishings": ["LED Task Lamp", "Acoustic Desk Partition"],
        "Binders": ["Heavy-Duty D-Ring Binder", "Archive Presentation Binder"],
        "Paper": ["Premium Copy Paper Case", "Recycled Legal Pad Pack"],
        "Storage": ["Lockable File Cabinet", "Stackable Storage Bin"],
        "Appliances": ["Compact Office Shredder", "Rapid Laminator Pro"],
    }
    regions = {
        "West": ["California", "Washington", "Oregon", "Colorado"],
        "East": ["New York", "Pennsylvania", "Massachusetts", "New Jersey"],
        "Central": ["Texas", "Illinois", "Ohio", "Michigan"],
        "South": ["Florida", "Georgia", "North Carolina", "Virginia"],
    }
    segments = ["Consumer", "Corporate", "Home Office"]
    ship_modes = ["Standard Class", "Second Class", "First Class", "Same Day"]
    customers = [f"Customer {i:03d}" for i in range(1, 76)]

    start_date = pd.Timestamp("2022-01-03")
    order_offsets = rng.integers(0, 1080, size=num_rows)
    order_dates = [start_date + pd.Timedelta(days=int(d)) for d in order_offsets]
    ship_delays = rng.integers(1, 7, size=num_rows)
    ship_dates = [od + pd.Timedelta(days=int(sd)) for od, sd in zip(order_dates, ship_delays)]

    rows = []
    for idx in range(num_rows):
        cat = str(rng.choice(list(categories.keys()), p=[0.34, 0.28, 0.38]))
        sub_cat = str(rng.choice(categories[cat]))
        product = str(rng.choice(products_by_sub[sub_cat]))
        region = str(rng.choice(list(regions.keys())))
        state = str(rng.choice(regions[region]))
        cust_num = int(rng.integers(1, len(customers) + 1))
        discount = float(rng.choice([0.0, 0.1, 0.2, 0.3, 0.5], p=[0.48, 0.16, 0.22, 0.08, 0.06]))
        quantity = int(rng.integers(1, 9))
        base_price = float(rng.uniform(18, 420))
        if cat == "Technology":
            base_price *= 1.6
        elif sub_cat == "Tables":
            base_price *= 1.4
        sales = round(base_price * quantity * (1 - discount), 2)

        # Model realistic margin pressure from high discounts and heavy furniture
        margin = rng.uniform(0.12, 0.32) - (discount * 0.85)
        if sub_cat == "Tables":
            margin -= 0.10
        profit = round(sales * margin, 2)

        order_year = order_dates[idx].year
        rows.append(
            {
                "Row ID": idx + 1,
                "Order ID": f"DEMO-{order_year}-{100000 + (idx // 2)}",
                "Order Date": order_dates[idx].strftime("%Y-%m-%d"),
                "Ship Date": ship_dates[idx].strftime("%Y-%m-%d"),
                "Ship Mode": str(rng.choice(ship_modes, p=[0.58, 0.20, 0.15, 0.07])),
                "Customer ID": f"CUST-{cust_num:03d}",
                "Customer Name": customers[cust_num - 1],
                "Segment": str(rng.choice(segments, p=[0.52, 0.30, 0.18])),
                "Country": "United States",
                "City": f"{state} Metro",
                "State": state,
                "Region": region,
                "Product ID": f"{cat[:3].upper()}-{sub_cat[:3].upper()}-{100 + (idx % 30)}",
                "Category": cat,
                "Sub-Category": sub_cat,
                "Product Name": product,
                "Sales": sales,
                "Quantity": quantity,
                "Discount": discount,
                "Profit": profit,
            }
        )

    df = pd.DataFrame(rows)
    return LoadResult(
        dataframe=df,
        source_label="Synthetic Demo Dataset (Sample Structure Only)",
        encoding_used="memory",
        is_demo=True,
        missing_optional_columns=[],
        warnings=[
            "DEMONSTRATION DATA ONLY: These records are synthetically generated for testing the interface and do not represent real business performance."
        ],
    )
