"""Exploratory data analysis, filtering, KPI calculations, and automated insights."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Iterable, Sequence

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class KPISummary:
    """Core business metrics computed from the active dataset slice."""

    total_sales: float
    total_profit: float
    total_orders: int
    total_quantity: int
    avg_order_value: float
    profit_margin_pct: float
    unique_customers: int
    total_records: int


def apply_filters(
    df: pd.DataFrame,
    date_range: tuple[date | pd.Timestamp, date | pd.Timestamp] | None = None,
    regions: Sequence[str] | None = None,
    categories: Sequence[str] | None = None,
    segments: Sequence[str] | None = None,
    ship_modes: Sequence[str] | None = None,
) -> pd.DataFrame:
    """Filter the sales DataFrame using sidebar global filter selections."""
    if df.empty:
        return df.copy()

    mask = pd.Series(True, index=df.index)

    if date_range is not None and len(date_range) == 2 and "Order Date" in df.columns:
        start_dt = pd.Timestamp(date_range[0])
        end_dt = pd.Timestamp(date_range[1]) + pd.Timedelta(days=1) - pd.Timedelta(nanoseconds=1)
        mask &= (df["Order Date"] >= start_dt) & (df["Order Date"] <= end_dt)

    filter_pairs: tuple[tuple[str, Sequence[str] | None], ...] = (
        ("Region", regions),
        ("Category", categories),
        ("Segment", segments),
        ("Ship Mode", ship_modes),
    )
    for col, selected in filter_pairs:
        if selected is not None and col in df.columns:
            mask &= df[col].isin(list(selected))

    return df.loc[mask].copy()


def calculate_kpis(df: pd.DataFrame) -> KPISummary:
    """Compute top-level sales, profit, order, and customer KPIs."""
    if df.empty:
        return KPISummary(
            total_sales=0.0,
            total_profit=0.0,
            total_orders=0,
            total_quantity=0,
            avg_order_value=0.0,
            profit_margin_pct=0.0,
            unique_customers=0,
            total_records=0,
        )

    total_sales = float(df["Sales"].sum())
    total_profit = float(df["Profit"].sum())
    total_orders = int(df["Order ID"].nunique()) if "Order ID" in df.columns else int(len(df))
    total_quantity = int(df["Quantity"].sum()) if "Quantity" in df.columns else 0
    avg_order_value = total_sales / total_orders if total_orders > 0 else 0.0
    profit_margin_pct = (total_profit / total_sales * 100.0) if total_sales != 0 else 0.0
    unique_customers = int(df["Customer ID"].nunique()) if "Customer ID" in df.columns else 0

    return KPISummary(
        total_sales=total_sales,
        total_profit=total_profit,
        total_orders=total_orders,
        total_quantity=total_quantity,
        avg_order_value=avg_order_value,
        profit_margin_pct=profit_margin_pct,
        unique_customers=unique_customers,
        total_records=int(len(df)),
    )


def _aggregate_metrics(
    df: pd.DataFrame,
    group_cols: list[str] | str,
    sort_by: str | None = "Sales",
    ascending: bool = False,
) -> pd.DataFrame:
    """Shared aggregation helper for revenue, profit, orders, quantity, and margin."""
    cols = [group_cols] if isinstance(group_cols, str) else list(group_cols)
    if df.empty:
        return pd.DataFrame(
            columns=[*cols, "Sales", "Profit", "Quantity", "Orders", "Profit Margin (%)"]
        )

    grouped = (
        df.groupby(cols, as_index=False)
        .agg(
            Sales=("Sales", "sum"),
            Profit=("Profit", "sum"),
            Quantity=("Quantity", "sum"),
            Orders=("Order ID", "nunique"),
        )
    )
    grouped["Profit Margin (%)"] = np.where(
        grouped["Sales"] != 0,
        (grouped["Profit"] / grouped["Sales"]) * 100.0,
        0.0,
    )

    if sort_by and sort_by in grouped.columns:
        grouped = grouped.sort_values(by=sort_by, ascending=ascending).reset_index(drop=True)
    return grouped


def monthly_performance(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate monthly sales, profit, orders, and margin sorted chronologically."""
    if df.empty:
        return pd.DataFrame(
            columns=["Month Start", "Year-Month", "Sales", "Profit", "Quantity", "Orders", "Profit Margin (%)"]
        )

    temp = df.copy()
    temp["Month Start"] = temp["Order Date"].dt.to_period("M").dt.to_timestamp()
    grouped = _aggregate_metrics(temp, ["Month Start"], sort_by="Month Start", ascending=True)
    grouped["Year-Month"] = grouped["Month Start"].dt.strftime("%Y-%m")
    return grouped


def weekly_performance(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate weekly sales and profit sorted chronologically."""
    if df.empty:
        return pd.DataFrame(
            columns=["Week Start", "Sales", "Profit", "Quantity", "Orders", "Profit Margin (%)"]
        )

    temp = df.copy()
    temp["Week Start"] = temp["Order Date"].dt.to_period("W").apply(lambda p: p.start_time)
    return _aggregate_metrics(temp, ["Week Start"], sort_by="Week Start", ascending=True)


def yearly_performance(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate yearly sales, profit, and year-over-year sales growth."""
    if df.empty:
        return pd.DataFrame(
            columns=["Order Year", "Sales", "Profit", "Quantity", "Orders", "Profit Margin (%)", "YoY Sales Growth (%)"]
        )

    temp = df.copy()
    if "Order Year" not in temp.columns:
        temp["Order Year"] = temp["Order Date"].dt.year
    grouped = _aggregate_metrics(temp, ["Order Year"], sort_by="Order Year", ascending=True)
    grouped["YoY Sales Growth (%)"] = grouped["Sales"].pct_change() * 100.0
    return grouped


def category_performance(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate sales and profit metrics by Category with revenue share."""
    grouped = _aggregate_metrics(df, ["Category"], sort_by="Sales", ascending=False)
    total_sales = float(grouped["Sales"].sum()) if not grouped.empty else 0.0
    grouped["Sales Share (%)"] = np.where(
        total_sales != 0,
        (grouped["Sales"] / total_sales) * 100.0,
        0.0,
    )
    return grouped


def subcategory_performance(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate sales and profit metrics by Category and Sub-Category."""
    return _aggregate_metrics(df, ["Category", "Sub-Category"], sort_by="Sales", ascending=False)


def region_performance(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate sales and profit metrics by Region with revenue share."""
    grouped = _aggregate_metrics(df, ["Region"], sort_by="Sales", ascending=False)
    total_sales = float(grouped["Sales"].sum()) if not grouped.empty else 0.0
    grouped["Sales Share (%)"] = np.where(
        total_sales != 0,
        (grouped["Sales"] / total_sales) * 100.0,
        0.0,
    )
    return grouped


def state_performance(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate sales and profit metrics by State and Region."""
    return _aggregate_metrics(df, ["Region", "State"], sort_by="Sales", ascending=False)


def segment_performance(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate sales, profit, unique customers, and revenue share by Customer Segment."""
    if df.empty:
        return pd.DataFrame(
            columns=["Segment", "Sales", "Profit", "Quantity", "Orders", "Customers", "Profit Margin (%)", "Sales Share (%)"]
        )

    grouped = (
        df.groupby("Segment", as_index=False)
        .agg(
            Sales=("Sales", "sum"),
            Profit=("Profit", "sum"),
            Quantity=("Quantity", "sum"),
            Orders=("Order ID", "nunique"),
            Customers=("Customer ID", "nunique"),
        )
        .sort_values(by="Sales", ascending=False)
        .reset_index(drop=True)
    )
    total_sales = float(grouped["Sales"].sum())
    grouped["Profit Margin (%)"] = np.where(
        grouped["Sales"] != 0, (grouped["Profit"] / grouped["Sales"]) * 100.0, 0.0
    )
    grouped["Sales Share (%)"] = np.where(
        total_sales != 0, (grouped["Sales"] / total_sales) * 100.0, 0.0
    )
    return grouped


def product_performance(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate sales, profit, quantity, and orders for each product."""
    return _aggregate_metrics(df, ["Category", "Sub-Category", "Product Name"], sort_by="Sales", ascending=False)


def top_products_by_sales(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """Return top N products ranked by total sales."""
    return product_performance(df).head(n).reset_index(drop=True)


def bottom_products_by_sales(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """Return bottom N products ranked by total sales."""
    perf = product_performance(df)
    if perf.empty:
        return perf
    return perf.sort_values(by="Sales", ascending=True).head(n).reset_index(drop=True)


def top_profitable_products(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """Return top N products ranked by total profit."""
    perf = product_performance(df)
    if perf.empty:
        return perf
    return perf.sort_values(by="Profit", ascending=False).head(n).reset_index(drop=True)


def least_profitable_products(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """Return bottom N products ranked by total profit (including loss-making products)."""
    perf = product_performance(df)
    if perf.empty:
        return perf
    return perf.sort_values(by="Profit", ascending=True).head(n).reset_index(drop=True)


def top_customers(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """Return top N customers ranked by total sales with revenue contribution %."""
    if df.empty:
        return pd.DataFrame(
            columns=["Customer ID", "Customer Name", "Segment", "Sales", "Profit", "Orders", "Quantity", "Revenue Share (%)"]
        )

    grouped = (
        df.groupby(["Customer ID", "Customer Name", "Segment"], as_index=False)
        .agg(
            Sales=("Sales", "sum"),
            Profit=("Profit", "sum"),
            Orders=("Order ID", "nunique"),
            Quantity=("Quantity", "sum"),
        )
        .sort_values(by="Sales", ascending=False)
        .reset_index(drop=True)
    )
    total_sales = float(df["Sales"].sum())
    grouped["Revenue Share (%)"] = np.where(
        total_sales != 0, (grouped["Sales"] / total_sales) * 100.0, 0.0
    )
    return grouped.head(n).reset_index(drop=True)


def customer_repeat_analysis(df: pd.DataFrame) -> tuple[dict[str, float | int], pd.DataFrame]:
    """Analyze single-order vs repeat customers based on distinct Order IDs per Customer ID."""
    if df.empty or "Customer ID" not in df.columns or "Order ID" not in df.columns:
        return {
            "total_customers": 0,
            "repeat_customers": 0,
            "one_time_customers": 0,
            "repeat_rate_pct": 0.0,
            "avg_orders_per_customer": 0.0,
        }, pd.DataFrame(columns=["Order Frequency Group", "Customers", "Total Sales", "Total Profit"])

    cust_orders = (
        df.groupby("Customer ID", as_index=False)
        .agg(
            Orders=("Order ID", "nunique"),
            Sales=("Sales", "sum"),
            Profit=("Profit", "sum"),
        )
    )
    cust_orders["Order Frequency Group"] = np.where(
        cust_orders["Orders"] >= 2,
        "Repeat Customers (2+ Orders)",
        "One-Time Customers (1 Order)",
    )

    total_customers = int(len(cust_orders))
    repeat_customers = int((cust_orders["Orders"] >= 2).sum())
    one_time_customers = total_customers - repeat_customers
    repeat_rate = (repeat_customers / total_customers * 100.0) if total_customers > 0 else 0.0
    avg_orders = float(cust_orders["Orders"].mean()) if total_customers > 0 else 0.0

    summary_df = (
        cust_orders.groupby("Order Frequency Group", as_index=False)
        .agg(
            Customers=("Customer ID", "count"),
            Total_Sales=("Sales", "sum"),
            Total_Profit=("Profit", "sum"),
        )
        .rename(columns={"Total_Sales": "Total Sales", "Total_Profit": "Total Profit"})
    )

    metrics: dict[str, float | int] = {
        "total_customers": total_customers,
        "repeat_customers": repeat_customers,
        "one_time_customers": one_time_customers,
        "repeat_rate_pct": repeat_rate,
        "avg_orders_per_customer": avg_orders,
    }
    return metrics, summary_df


def discount_profit_analysis(df: pd.DataFrame) -> tuple[float | None, pd.DataFrame]:
    """Compute Discount-Profit correlation and profitability across discount tiers."""
    if df.empty or "Discount" not in df.columns or "Profit" not in df.columns:
        return None, pd.DataFrame(
            columns=["Discount Band", "Records", "Avg Discount (%)", "Sales", "Profit", "Avg Profit", "Profit Margin (%)"]
        )

    corr_val: float | None = None
    if df["Discount"].nunique() > 1 and df["Profit"].nunique() > 1:
        corr = df["Discount"].corr(df["Profit"])
        if pd.notna(corr):
            corr_val = float(corr)

    temp = df.copy()
    bins = [-0.001, 0.0, 0.15, 0.30, 1.01]
    labels = ["No Discount (0%)", "Low (1% - 15%)", "Medium (16% - 30%)", "High (> 30%)"]
    temp["Discount Band"] = pd.cut(temp["Discount"].clip(0, 1), bins=bins, labels=labels)

    grouped = (
        temp.groupby("Discount Band", observed=False, as_index=False)
        .agg(
            Records=("Profit", "count"),
            Avg_Discount=("Discount", "mean"),
            Sales=("Sales", "sum"),
            Profit=("Profit", "sum"),
            Avg_Profit=("Profit", "mean"),
        )
        .rename(columns={"Avg_Discount": "Avg Discount (%)", "Avg_Profit": "Avg Profit"})
    )
    grouped["Avg Discount (%)"] = grouped["Avg Discount (%)"].fillna(0.0) * 100.0
    grouped["Profit Margin (%)"] = np.where(
        grouped["Sales"] != 0,
        (grouped["Profit"] / grouped["Sales"]) * 100.0,
        0.0,
    )
    return corr_val, grouped


def category_region_matrix(df: pd.DataFrame, metric: str = "Sales") -> pd.DataFrame:
    """Create a Category x Region pivot table for heatmap visualization."""
    if df.empty or metric not in {"Sales", "Profit"}:
        return pd.DataFrame()
    pivot = df.pivot_table(
        index="Category",
        columns="Region",
        values=metric,
        aggfunc="sum",
        fill_value=0.0,
    )
    return pivot


def generate_business_insights(df: pd.DataFrame) -> list[dict[str, str]]:
    """Generate factual, data-driven business insights strictly from active calculations."""
    if df.empty:
        return [
            {
                "title": "No Matching Records",
                "detail": "Adjust your active sidebar filters to view calculated insights.",
            }
        ]

    insights: list[dict[str, str]] = []
    kpis = calculate_kpis(df)

    # 1. Top Category
    cat_df = category_performance(df)
    if not cat_df.empty:
        top_cat = cat_df.iloc[0]
        top_profit_cat = cat_df.sort_values("Profit", ascending=False).iloc[0]
        insights.append(
            {
                "title": "Leading Product Category",
                "detail": (
                    f"{top_cat['Category']} generates the highest revenue at "
                    f"${top_cat['Sales']:,.2f} ({top_cat['Sales Share (%)']:.1f}% of total sales). "
                    f"By profit, {top_profit_cat['Category']} leads with "
                    f"${top_profit_cat['Profit']:,.2f} ({top_profit_cat['Profit Margin (%)']:.1f}% margin)."
                ),
            }
        )

    # 2. Region Performance
    reg_df = region_performance(df)
    if not reg_df.empty:
        best_reg = reg_df.sort_values("Profit", ascending=False).iloc[0]
        worst_reg = reg_df.sort_values("Profit", ascending=True).iloc[0]
        insights.append(
            {
                "title": "Regional Profitability Spread",
                "detail": (
                    f"{best_reg['Region']} achieves the highest profit at ${best_reg['Profit']:,.2f} "
                    f"(from ${best_reg['Sales']:,.2f} in sales). "
                    f"{worst_reg['Region']} has the lowest profit at ${worst_reg['Profit']:,.2f}."
                ),
            }
        )

    # 3. Sub-Category / Loss-making Products
    sub_df = subcategory_performance(df)
    prod_df = product_performance(df)
    if not prod_df.empty:
        loss_products = prod_df[prod_df["Profit"] < 0]
        worst_prod = prod_df.sort_values("Profit", ascending=True).iloc[0]
        if not loss_products.empty:
            total_loss = float(loss_products["Profit"].sum())
            insights.append(
                {
                    "title": "Profitability Risk Products",
                    "detail": (
                        f"{len(loss_products)} product(s) generated a net loss totaling "
                        f"${abs(total_loss):,.2f}. The lowest-profit item is "
                        f"'{worst_prod['Product Name']}' (${worst_prod['Profit']:,.2f})."
                    ),
                }
            )
        elif not sub_df.empty:
            low_sub = sub_df.sort_values("Profit Margin (%)", ascending=True).iloc[0]
            insights.append(
                {
                    "title": "Lowest Margin Sub-Category",
                    "detail": (
                        f"All products are currently profitable in this slice; however, "
                        f"{low_sub['Sub-Category']} has the tightest margin at "
                        f"{low_sub['Profit Margin (%)']:.1f}%."
                    ),
                }
            )

    # 4. Sales Over Time
    yr_df = yearly_performance(df)
    mo_df = monthly_performance(df)
    if len(yr_df) >= 2:
        latest = yr_df.iloc[-1]
        prev = yr_df.iloc[-2]
        yoy = latest["YoY Sales Growth (%)"]
        peak_month = mo_df.sort_values("Sales", ascending=False).iloc[0] if not mo_df.empty else None
        peak_note = (
            f" Peak monthly sales occurred in {peak_month['Year-Month']} (${peak_month['Sales']:,.2f})."
            if peak_month is not None
            else ""
        )
        if pd.notna(yoy) and np.isfinite(yoy):
            direction = "grew" if yoy >= 0 else "declined"
            trend_sentence = (
                f"Annual sales {direction} by {abs(yoy):.1f}% from {int(prev['Order Year'])} "
                f"(${prev['Sales']:,.2f}) to {int(latest['Order Year'])} (${latest['Sales']:,.2f})."
            )
        else:
            trend_sentence = (
                f"Annual sales moved from ${prev['Sales']:,.2f} in {int(prev['Order Year'])} "
                f"to ${latest['Sales']:,.2f} in {int(latest['Order Year'])}."
            )
        insights.append(
            {
                "title": "Sales Trend Over Time",
                "detail": f"{trend_sentence}{peak_note}",
            }
        )
    elif not mo_df.empty:
        peak_month = mo_df.sort_values("Sales", ascending=False).iloc[0]
        low_month = mo_df.sort_values("Sales", ascending=True).iloc[0]
        insights.append(
            {
                "title": "Monthly Sales Dynamics",
                "detail": (
                    f"Across {len(mo_df)} active month(s), peak sales occurred in "
                    f"{peak_month['Year-Month']} (${peak_month['Sales']:,.2f}) and lowest in "
                    f"{low_month['Year-Month']} (${low_month['Sales']:,.2f})."
                ),
            }
        )

    # 5. Discount vs Profit Relationship
    corr_val, disc_bands = discount_profit_analysis(df)
    if not disc_bands.empty:
        no_disc = disc_bands.loc[disc_bands["Discount Band"] == "No Discount (0%)"]
        high_disc = disc_bands.loc[disc_bands["Discount Band"] == "High (> 30%)"]
        corr_text = (
            f"Pearson correlation between discount and profit is {corr_val:.2f}. "
            if corr_val is not None
            else ""
        )
        if not no_disc.empty and not high_disc.empty and int(high_disc["Records"].iloc[0]) > 0:
            insights.append(
                {
                    "title": "Discount Impact on Profitability",
                    "detail": (
                        f"{corr_text}Orders with 0% discount average ${no_disc['Avg Profit'].iloc[0]:,.2f} "
                        f"profit per line item ({no_disc['Profit Margin (%)'].iloc[0]:.1f}% margin), whereas "
                        f"orders with >30% discount average ${high_disc['Avg Profit'].iloc[0]:,.2f} "
                        f"({high_disc['Profit Margin (%)'].iloc[0]:.1f}% margin)."
                    ),
                }
            )
        elif corr_val is not None:
            insights.append(
                {
                    "title": "Discount vs. Profit Correlation",
                    "detail": (
                        f"{corr_text}Overall profit margin across {kpis.total_records:,} line items "
                        f"is {kpis.profit_margin_pct:.1f}%."
                    ),
                }
            )

    # 6. Customer Segment & Repeat Behavior
    seg_df = segment_performance(df)
    repeat_metrics, _ = customer_repeat_analysis(df)
    if not seg_df.empty:
        top_seg = seg_df.iloc[0]
        insights.append(
            {
                "title": "Customer Segment Contribution",
                "detail": (
                    f"The {top_seg['Segment']} segment drives {top_seg['Sales Share (%)']:.1f}% of revenue "
                    f"(${top_seg['Sales']:,.2f} across {int(top_seg['Orders']):,} orders). "
                    f"Overall repeat customer rate (2+ orders) is {repeat_metrics['repeat_rate_pct']:.1f}%."
                ),
            }
        )

    return insights


def build_text_summary_report(
    df: pd.DataFrame,
    source_label: str,
    insights: Iterable[dict[str, str]] | None = None,
) -> str:
    """Build a downloadable plain-text/Markdown summary report from the active dataset."""
    kpis = calculate_kpis(df)
    cat_df = category_performance(df)
    reg_df = region_performance(df)
    computed_insights = list(insights) if insights is not None else generate_business_insights(df)

    lines: list[str] = [
        "# Sales Data Analysis Summary Report",
        f"Dataset Source: {source_label}",
        f"Active Line Items: {kpis.total_records:,}",
        "",
        "## Key Performance Indicators",
        f"- Total Sales: ${kpis.total_sales:,.2f}",
        f"- Total Profit: ${kpis.total_profit:,.2f}",
        f"- Profit Margin: {kpis.profit_margin_pct:.2f}%",
        f"- Total Orders: {kpis.total_orders:,}",
        f"- Total Quantity Sold: {kpis.total_quantity:,}",
        f"- Average Order Value: ${kpis.avg_order_value:,.2f}",
        f"- Unique Customers: {kpis.unique_customers:,}",
        "",
        "## Category Breakdown",
    ]
    for _, row in cat_df.iterrows():
        lines.append(
            f"- {row['Category']}: Sales ${row['Sales']:,.2f} ({row['Sales Share (%)']:.1f}%), "
            f"Profit ${row['Profit']:,.2f}, Margin {row['Profit Margin (%)']:.1f}%"
        )

    lines.append("")
    lines.append("## Regional Breakdown")
    for _, row in reg_df.iterrows():
        lines.append(
            f"- {row['Region']}: Sales ${row['Sales']:,.2f} ({row['Sales Share (%)']:.1f}%), "
            f"Profit ${row['Profit']:,.2f}, Margin {row['Profit Margin (%)']:.1f}%"
        )

    lines.append("")
    lines.append("## Automated Business Insights")
    for item in computed_insights:
        lines.append(f"- **{item['title']}**: {item['detail']}")

    return "\n".join(lines)
