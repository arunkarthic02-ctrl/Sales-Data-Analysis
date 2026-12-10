"""Automated pytest suite for data loading, cleaning, analysis, filtering, and visualizations."""

from __future__ import annotations

import io
from pathlib import Path

import pandas as pd
import pytest

from src.analysis import (
    apply_filters,
    build_text_summary_report,
    calculate_kpis,
    category_performance,
    customer_repeat_analysis,
    discount_profit_analysis,
    generate_business_insights,
    least_profitable_products,
    monthly_performance,
    region_performance,
    segment_performance,
    subcategory_performance,
    top_customers,
    top_products_by_sales,
    top_profitable_products,
    yearly_performance,
)
from src.data_cleaning import clean_sales_data, cleaning_summary_table
from src.data_loader import (
    DatasetLoadError,
    create_demo_dataset,
    load_csv_from_path,
    load_csv_from_upload,
)
from src.visualizations import (
    create_static_summary_png,
    plot_category_donut,
    plot_discount_profit_scatter,
    plot_horizontal_bar,
    plot_monthly_sales_profit_trend,
)


def _sample_raw_dataframe() -> pd.DataFrame:
    """Create a small deterministic Superstore-compatible raw DataFrame for unit tests."""
    return pd.DataFrame(
        [
            {
                "Row ID": 1,
                "Order ID": "ORD-1001",
                "Order Date": "2023-01-15",
                "Ship Date": "2023-01-18",
                "Ship Mode": "Standard Class",
                "Customer ID": "C-1",
                "Customer Name": "Alice",
                "Segment": "Consumer",
                "Country": "United States",
                "City": "Seattle",
                "State": "Washington",
                "Region": "West",
                "Product ID": "TEC-1",
                "Category": "Technology",
                "Sub-Category": "Phones",
                "Product Name": "Phone Pro",
                "Sales": "1000.00",
                "Quantity": 2,
                "Discount": 0.0,
                "Profit": 250.0,
            },
            {
                "Row ID": 2,
                "Order ID": "ORD-1002",
                "Order Date": "2023-02-10",
                "Ship Date": "2023-02-12",
                "Ship Mode": "Second Class",
                "Customer ID": "C-1",
                "Customer Name": "Alice",
                "Segment": "Consumer",
                "Country": "United States",
                "City": "Seattle",
                "State": "Washington",
                "Region": "West",
                "Product ID": "FUR-1",
                "Category": "Furniture",
                "Sub-Category": "Tables",
                "Product Name": "Oak Table",
                "Sales": "$500.00",
                "Quantity": 1,
                "Discount": 0.4,
                "Profit": -100.0,
            },
            {
                "Row ID": 3,
                "Order ID": "ORD-1003",
                "Order Date": "2024-03-05",
                "Ship Date": "2024-03-08",
                "Ship Mode": "First Class",
                "Customer ID": "C-2",
                "Customer Name": "Bob",
                "Segment": "Corporate",
                "Country": "United States",
                "City": "New York",
                "State": "New York",
                "Region": "East",
                "Product ID": "OFF-1",
                "Category": "Office Supplies",
                "Sub-Category": "Paper",
                "Product Name": "Copy Paper",
                "Sales": 200.0,
                "Quantity": 4,
                "Discount": 0.1,
                "Profit": 50.0,
            },
        ]
    )


def test_load_csv_from_path_with_cp1252_encoding(tmp_path: Path) -> None:
    df = _sample_raw_dataframe()
    df.loc[0, "Product Name"] = "Café Printer — Special"
    csv_path = tmp_path / "superstore_cp1252.csv"
    csv_path.write_bytes(df.to_csv(index=False).encode("cp1252"))

    result = load_csv_from_path(csv_path)
    assert len(result.dataframe) == 3
    assert result.encoding_used in ("cp1252", "latin1", "iso-8859-1")
    assert result.is_demo is False
    assert "Café Printer — Special" in result.dataframe["Product Name"].values


def test_load_csv_from_upload_normalizes_headers() -> None:
    df = _sample_raw_dataframe().rename(columns={"Order ID": " order id ", "Sales": "sales"})
    payload = io.BytesIO(df.to_csv(index=False).encode("utf-8"))

    result = load_csv_from_upload(payload, filename="custom.csv")
    assert "Order ID" in result.dataframe.columns
    assert "Sales" in result.dataframe.columns
    assert result.source_label == "custom.csv"


def test_missing_file_and_invalid_dataset_raise_clear_errors(tmp_path: Path) -> None:
    with pytest.raises(DatasetLoadError, match="Expected dataset file was not found"):
        load_csv_from_path(tmp_path / "missing.csv")

    empty_buf = io.BytesIO(b"   \n")
    with pytest.raises(DatasetLoadError, match="empty"):
        load_csv_from_upload(empty_buf, "empty.csv")

    bad_cols_buf = io.BytesIO(b"ColA,ColB\n1,2\n")
    with pytest.raises(DatasetLoadError, match="missing required columns"):
        load_csv_from_upload(bad_cols_buf, "bad.csv")


def test_data_cleaning_handles_duplicates_missing_and_invalid_records() -> None:
    raw = _sample_raw_dataframe()
    # Add exact duplicate of row 0
    dup_row = raw.iloc[[0]].copy()
    # Add row with missing categorical + missing discount + invalid ship date earlier than order date
    anomalous_row = raw.iloc[[2]].copy()
    anomalous_row["Row ID"] = 4
    anomalous_row["Order ID"] = "ORD-1004"
    anomalous_row["Segment"] = None
    anomalous_row["Discount"] = None
    anomalous_row["Ship Date"] = "2024-03-01"  # Earlier than 2024-03-05
    # Add unrecoverable row missing Sales
    broken_row = raw.iloc[[2]].copy()
    broken_row["Row ID"] = 5
    broken_row["Order ID"] = "ORD-1005"
    broken_row["Sales"] = "not-a-number"

    dirty_df = pd.concat([raw, dup_row, anomalous_row, broken_row], ignore_index=True)
    cleaned, report = clean_sales_data(dirty_df)

    assert report.rows_before == 6
    assert report.duplicates_detected == 1
    assert report.duplicates_removed == 1
    assert report.rows_after == 4  # 6 - 1 duplicate - 1 unrecoverable row
    assert pd.api.types.is_datetime64_any_dtype(cleaned["Order Date"])
    assert pd.api.types.is_numeric_dtype(cleaned["Sales"])
    assert pd.api.types.is_numeric_dtype(cleaned["Profit"])
    assert "Unknown" in cleaned["Segment"].values
    assert report.invalid_records_summary["Ship Date Earlier Than Order Date"] == 1
    assert report.total_missing_after == 0

    summary_tbl = cleaning_summary_table(report)
    assert list(summary_tbl["Metric"]) == [
        "Total Rows",
        "Total Columns",
        "Exact Duplicate Rows",
        "Total Missing Values",
    ]


def test_sales_and_profit_calculations() -> None:
    cleaned, _ = clean_sales_data(_sample_raw_dataframe())
    kpis = calculate_kpis(cleaned)

    assert kpis.total_sales == pytest.approx(1700.0)
    assert kpis.total_profit == pytest.approx(200.0)
    assert kpis.total_orders == 3
    assert kpis.total_quantity == 7
    assert kpis.avg_order_value == pytest.approx(1700.0 / 3.0)
    assert kpis.profit_margin_pct == pytest.approx((200.0 / 1700.0) * 100.0)
    assert kpis.unique_customers == 2

    cat_df = category_performance(cleaned)
    assert cat_df.iloc[0]["Category"] == "Technology"
    assert cat_df.iloc[0]["Sales"] == pytest.approx(1000.0)

    sub_df = subcategory_performance(cleaned)
    assert len(sub_df) == 3

    reg_df = region_performance(cleaned)
    assert set(reg_df["Region"]) == {"West", "East"}

    seg_df = segment_performance(cleaned)
    assert seg_df.iloc[0]["Segment"] == "Consumer"

    top_sales = top_products_by_sales(cleaned, n=2)
    assert top_sales.iloc[0]["Product Name"] == "Phone Pro"

    top_prof = top_profitable_products(cleaned, n=1)
    assert top_prof.iloc[0]["Product Name"] == "Phone Pro"

    least_prof = least_profitable_products(cleaned, n=1)
    assert least_prof.iloc[0]["Product Name"] == "Oak Table"
    assert least_prof.iloc[0]["Profit"] == pytest.approx(-100.0)

    yr_df = yearly_performance(cleaned)
    assert list(yr_df["Order Year"]) == [2023, 2024]

    mo_df = monthly_performance(cleaned)
    assert len(mo_df) == 3

    top_cust = top_customers(cleaned, n=2)
    assert top_cust.iloc[0]["Customer Name"] == "Alice"

    repeat_metrics, _ = customer_repeat_analysis(cleaned)
    assert repeat_metrics["total_customers"] == 2
    assert repeat_metrics["repeat_customers"] == 1
    assert repeat_metrics["repeat_rate_pct"] == pytest.approx(50.0)

    corr_val, disc_bands = discount_profit_analysis(cleaned)
    assert corr_val is not None and corr_val < 0
    assert not disc_bands.empty


def test_filtering_logic_and_empty_handling() -> None:
    cleaned, _ = clean_sales_data(_sample_raw_dataframe())

    west_only = apply_filters(cleaned, regions=["West"])
    assert len(west_only) == 2
    assert calculate_kpis(west_only).total_sales == pytest.approx(1500.0)

    date_filtered = apply_filters(
        cleaned,
        date_range=(pd.Timestamp("2024-01-01").date(), pd.Timestamp("2024-12-31").date()),
    )
    assert len(date_filtered) == 1
    assert date_filtered.iloc[0]["Order ID"] == "ORD-1003"

    empty_filtered = apply_filters(cleaned, categories=["NonExistent"])
    assert empty_filtered.empty
    empty_kpis = calculate_kpis(empty_filtered)
    assert empty_kpis.total_sales == 0.0
    assert empty_kpis.total_orders == 0


def test_insights_report_and_visualizations() -> None:
    demo = create_demo_dataset(num_rows=120, seed=7)
    assert demo.is_demo is True
    cleaned, _ = clean_sales_data(demo.dataframe)

    insights = generate_business_insights(cleaned)
    assert len(insights) >= 4
    report = build_text_summary_report(cleaned, demo.source_label, insights=insights)
    assert "# Sales Data Analysis Summary Report" in report
    assert "Total Sales:" in report

    # Visualization smoke checks (populated & empty)
    mo_df = monthly_performance(cleaned)
    cat_df = category_performance(cleaned)
    reg_df = region_performance(cleaned)

    assert len(plot_monthly_sales_profit_trend(mo_df).data) == 2
    assert len(plot_category_donut(cat_df).data) == 1
    assert len(plot_discount_profit_scatter(cleaned).data) >= 1
    assert len(plot_monthly_sales_profit_trend(mo_df.iloc[0:0]).data) == 0

    png_bytes = create_static_summary_png(cat_df, reg_df)
    assert png_bytes.startswith(b"\x89PNG")

    donut_fig = plot_category_donut(cat_df)
    assert float(donut_fig.layout.legend.y) < 0

    # Ensure long product names with identical prefixes stay as separate bars
    collision_df = pd.DataFrame(
        [
            {"Product Name": "Acme Ultra High-Speed Laser Printer Model A-100", "Sales": 400.0},
            {"Product Name": "Acme Ultra High-Speed Laser Printer Model B-200", "Sales": 800.0},
        ]
    )
    hbar = plot_horizontal_bar(collision_df, "Product Name", "Sales", "Products", "Sales")
    assert list(hbar.data[0].y) == [0, 1]
    assert len(hbar.data[0].x) == 2


def test_zero_prior_year_sales_insights_and_csv_roundtrip() -> None:
    raw = _sample_raw_dataframe()
    raw.loc[raw["Order Date"].str.startswith("2023"), "Sales"] = 0.0
    cleaned, _ = clean_sales_data(raw)
    insights = generate_business_insights(cleaned)
    combined = " ".join(item["detail"] for item in insights)
    assert "inf%" not in combined.lower()
    assert "nan%" not in combined.lower()

    # CSV download -> re-upload round-trip
    csv_bytes = cleaned.to_csv(index=False).encode("utf-8")
    reloaded = load_csv_from_upload(io.BytesIO(csv_bytes), "cleaned_export.csv")
    assert len(reloaded.dataframe) == len(cleaned)

    # Combined filters across Segment and Ship Mode
    filtered = apply_filters(cleaned, segments=["Corporate"], ship_modes=["First Class"])
    assert len(filtered) == 1
    assert filtered.iloc[0]["Order ID"] == "ORD-1003"
