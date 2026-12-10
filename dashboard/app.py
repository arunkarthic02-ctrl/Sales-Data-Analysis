"""Interactive Sales Data Analysis & Business Intelligence Dashboard (Streamlit)."""

from __future__ import annotations

import html
import sys
from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st

# Ensure project root is importable when launched via `streamlit run dashboard/app.py`
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.analysis import (  # noqa: E402
    KPISummary,
    apply_filters,
    bottom_products_by_sales,
    build_text_summary_report,
    calculate_kpis,
    category_performance,
    category_region_matrix,
    customer_repeat_analysis,
    discount_profit_analysis,
    generate_business_insights,
    least_profitable_products,
    monthly_performance,
    product_performance,
    region_performance,
    segment_performance,
    state_performance,
    subcategory_performance,
    top_customers,
    top_products_by_sales,
    top_profitable_products,
    weekly_performance,
    yearly_performance,
)
from src.data_cleaning import CleaningReport, clean_sales_data, cleaning_summary_table  # noqa: E402
from src.data_loader import (  # noqa: E402
    DEFAULT_DATASET_PATH,
    DatasetLoadError,
    LoadResult,
    create_demo_dataset,
    default_dataset_exists,
    get_missing_dataset_instructions,
    load_csv_from_path,
    load_csv_from_upload,
)
from src.visualizations import (  # noqa: E402
    create_static_summary_png,
    plot_category_bar,
    plot_category_donut,
    plot_category_region_heatmap,
    plot_discount_band_margin,
    plot_discount_profit_scatter,
    plot_horizontal_bar,
    plot_monthly_profit_trend,
    plot_monthly_sales_profit_trend,
    plot_region_comparison,
    plot_repeat_customers_donut,
    plot_segment_performance,
    plot_weekly_sales_trend,
    plot_yearly_comparison,
)

st.set_page_config(
    page_title="Sales Data Analysis Dashboard",
    page_icon=":bar_chart:",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
    .block-container {
        padding-top: 1.4rem;
        padding-bottom: 2.2rem;
    }
    .kpi-card {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-left: 4px solid #2563EB;
        border-radius: 10px;
        padding: 1rem 1.1rem;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    }
    .kpi-card.profit-pos { border-left-color: #0D9488; }
    .kpi-card.profit-neg { border-left-color: #DC2626; }
    .kpi-label {
        font-size: 0.78rem;
        font-weight: 600;
        color: #64748B;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        margin-bottom: 0.3rem;
    }
    .kpi-value {
        font-size: 1.55rem;
        font-weight: 700;
        color: #0F172A;
        line-height: 1.2;
    }
    .kpi-sub {
        font-size: 0.78rem;
        color: #475569;
        margin-top: 0.3rem;
    }
    .insight-card {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 0.95rem 1.1rem;
        margin-bottom: 0.75rem;
    }
    .insight-title {
        font-size: 0.95rem;
        font-weight: 700;
        color: #1E3A8A;
        margin-bottom: 0.25rem;
    }
    .insight-body {
        font-size: 0.9rem;
        color: #334155;
        line-height: 1.45;
    }
    .section-subtitle {
        color: #475569;
        font-size: 0.95rem;
        margin-top: -0.4rem;
        margin-bottom: 1.1rem;
    }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

NAV_SECTIONS = (
    "Home / Overview",
    "Sales Analysis",
    "Profit Analysis",
    "Product Analysis",
    "Customer Analysis",
    "Regional Analysis",
    "Data Explorer",
)


@st.cache_data(show_spinner=False)
def _cached_load_path(path_str: str, mtime: float) -> tuple[LoadResult, pd.DataFrame, CleaningReport]:
    """Load and clean the local default CSV file, keyed by file modification time."""
    _ = mtime
    loaded = load_csv_from_path(path_str)
    cleaned, report = clean_sales_data(loaded.dataframe)
    return loaded, cleaned, report


@st.cache_data(show_spinner=False)
def _cached_load_upload(file_bytes: bytes, filename: str) -> tuple[LoadResult, pd.DataFrame, CleaningReport]:
    """Load and clean an uploaded CSV file."""
    import io

    loaded = load_csv_from_upload(io.BytesIO(file_bytes), filename=filename)
    cleaned, report = clean_sales_data(loaded.dataframe)
    return loaded, cleaned, report


@st.cache_data(show_spinner=False)
def _cached_load_demo() -> tuple[LoadResult, pd.DataFrame, CleaningReport]:
    """Create and clean the clearly labelled synthetic demo dataset."""
    loaded = create_demo_dataset()
    cleaned, report = clean_sales_data(loaded.dataframe)
    return loaded, cleaned, report


@st.cache_data(show_spinner=False)
def _cached_static_png(cat_df: pd.DataFrame, reg_df: pd.DataFrame) -> bytes:
    """Cache static Matplotlib/Seaborn overview PNG bytes for the active slice."""
    return create_static_summary_png(cat_df, reg_df)


def _render_kpi_card(title: str, value: str, subtitle: str = "", variant: str = "default") -> None:
    css_class = "kpi-card"
    if variant == "profit-pos":
        css_class += " profit-pos"
    elif variant == "profit-neg":
        css_class += " profit-neg"
    st.markdown(
        f"""
        <div class="{css_class}">
            <div class="kpi-label">{html.escape(title)}</div>
            <div class="kpi-value">{html.escape(value)}</div>
            <div class="kpi-sub">{html.escape(subtitle)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_kpi_row(kpis: KPISummary) -> None:
    cols = st.columns(5)
    with cols[0]:
        _render_kpi_card(
            "Total Sales",
            f"${kpis.total_sales:,.2f}",
            f"{kpis.total_records:,} line items",
        )
    with cols[1]:
        variant = "profit-pos" if kpis.total_profit >= 0 else "profit-neg"
        _render_kpi_card(
            "Total Profit",
            f"${kpis.total_profit:,.2f}",
            f"Margin: {kpis.profit_margin_pct:.1f}%",
            variant=variant,
        )
    with cols[2]:
        _render_kpi_card(
            "Total Orders",
            f"{kpis.total_orders:,}",
            f"{kpis.unique_customers:,} unique customers",
        )
    with cols[3]:
        _render_kpi_card(
            "Total Quantity",
            f"{kpis.total_quantity:,}",
            "Units sold",
        )
    with cols[4]:
        _render_kpi_card(
            "Average Order Value",
            f"${kpis.avg_order_value:,.2f}",
            "Revenue per order",
        )


def _render_insights_grid(insights: list[dict[str, str]]) -> None:
    cols = st.columns(2)
    for idx, item in enumerate(insights):
        with cols[idx % 2]:
            st.markdown(
                f"""
                <div class="insight-card">
                    <div class="insight-title">{html.escape(item["title"])}</div>
                    <div class="insight-body">{html.escape(item["detail"])}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def _format_currency_columns(df: pd.DataFrame) -> dict[str, st.column_config.NumberColumn]:
    """Return consistent Streamlit column formatting for financial and numeric metrics."""
    config: dict[str, st.column_config.NumberColumn] = {}
    for col in ("Sales", "Profit", "Avg Profit", "Total Sales", "Total Profit"):
        if col in df.columns:
            config[col] = st.column_config.NumberColumn(col, format="$%,.2f")
    for col in ("Profit Margin (%)", "Sales Share (%)", "Revenue Share (%)", "YoY Sales Growth (%)", "Avg Discount (%)"):
        if col in df.columns:
            config[col] = st.column_config.NumberColumn(col, format="%.2f%%")
    return config


def _render_missing_dataset_onboarding() -> None:
    st.title("Sales Data Analysis & Interactive Dashboard")
    st.info(
        "No real dataset is currently loaded. Follow the instructions below to load the Sample Superstore dataset, "
        "or upload a CSV file from the sidebar."
    )

    col1, col2 = st.columns([1.3, 1])
    with col1:
        st.subheader("Dataset Setup Instructions")
        st.code(get_missing_dataset_instructions(DEFAULT_DATASET_PATH), language="text")
        st.markdown(
            "**Required CSV columns:** `Order ID`, `Order Date`, `Ship Date`, `Ship Mode`, "
            "`Customer ID`, `Customer Name`, `Segment`, `State`, `Region`, `Category`, "
            "`Sub-Category`, `Product Name`, `Sales`, `Quantity`, `Discount`, `Profit`."
        )
    with col2:
        st.subheader("Explore with Demo Mode (Optional)")
        st.write(
            "If you want to preview the dashboard layout and charts before placing the real "
            "`Sample - Superstore.csv` file, you can load a clearly labelled synthetic demo dataset."
        )
        if st.button("Load Demo Dataset (Synthetic)", type="primary"):
            st.session_state["use_demo"] = True
            st.rerun()


def _resolve_active_dataset() -> tuple[LoadResult, pd.DataFrame, CleaningReport] | None:
    """Resolve data source priority: uploaded CSV -> local default CSV -> explicit demo mode."""
    st.sidebar.markdown("### 1. Dataset Source")
    uploaded = st.sidebar.file_uploader(
        "Upload Superstore CSV",
        type=["csv"],
        help="Upload a custom or Sample Superstore CSV file to analyze.",
    )

    if uploaded is not None:
        st.session_state["use_demo"] = False
        try:
            return _cached_load_upload(uploaded.getvalue(), uploaded.name)
        except DatasetLoadError as exc:
            st.error(f"Uploaded file error: {exc}")
            return None

    if default_dataset_exists(DEFAULT_DATASET_PATH):
        st.session_state["use_demo"] = False
        try:
            mtime = DEFAULT_DATASET_PATH.stat().st_mtime
            return _cached_load_path(str(DEFAULT_DATASET_PATH), mtime)
        except DatasetLoadError as exc:
            st.error(f"Failed to load `{DEFAULT_DATASET_PATH.name}`: {exc}")
            return None

    if st.session_state.get("use_demo", False):
        return _cached_load_demo()

    return None


def _render_sidebar_filters(df: pd.DataFrame, source_key: str) -> pd.DataFrame:
    """Render global sidebar filters and return the filtered DataFrame."""
    st.sidebar.markdown("---")
    st.sidebar.markdown("### 3. Global Filters")

    if df.empty or df["Order Date"].dropna().empty:
        st.sidebar.warning("No valid dated rows remain after cleaning.")
        return df.copy()

    min_date = df["Order Date"].min().date()
    max_date = df["Order Date"].max().date()

    date_selection = st.sidebar.date_input(
        "Order Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
        key=f"filter_date_{source_key}",
    )
    if isinstance(date_selection, tuple) and len(date_selection) == 2:
        date_range: tuple[date, date] = (date_selection[0], date_selection[1])
    elif isinstance(date_selection, list) and len(date_selection) == 2:
        date_range = (date_selection[0], date_selection[1])
    else:
        single_dt = date_selection if isinstance(date_selection, date) else min_date
        date_range = (single_dt, single_dt)

    region_opts = sorted(df["Region"].dropna().unique().tolist())
    category_opts = sorted(df["Category"].dropna().unique().tolist())
    segment_opts = sorted(df["Segment"].dropna().unique().tolist())
    ship_opts = sorted(df["Ship Mode"].dropna().unique().tolist())

    selected_regions = st.sidebar.multiselect("Region", region_opts, default=region_opts, key=f"filter_region_{source_key}")
    selected_categories = st.sidebar.multiselect("Category", category_opts, default=category_opts, key=f"filter_cat_{source_key}")
    selected_segments = st.sidebar.multiselect("Segment", segment_opts, default=segment_opts, key=f"filter_seg_{source_key}")
    selected_ships = st.sidebar.multiselect("Ship Mode", ship_opts, default=ship_opts, key=f"filter_ship_{source_key}")

    return apply_filters(
        df,
        date_range=date_range,
        regions=selected_regions,
        categories=selected_categories,
        segments=selected_segments,
        ship_modes=selected_ships,
    )


def _render_overview_page(
    filtered_df: pd.DataFrame,
    load_result: LoadResult,
    cleaning_report: CleaningReport,
) -> None:
    st.title("Sales Data Analysis & Interactive Dashboard")
    st.markdown(
        '<p class="section-subtitle">Executive overview of revenue, profitability, customer demand, and automated insights.</p>',
        unsafe_allow_html=True,
    )

    kpis = calculate_kpis(filtered_df)
    _render_kpi_row(kpis)
    st.markdown("")

    if filtered_df.empty:
        st.warning("No records match the current sidebar filters. Adjust your filter selection to view insights and charts.")
        return

    c1, c2 = st.columns([1.45, 1])
    with c1:
        mo_df = monthly_performance(filtered_df)
        st.plotly_chart(plot_monthly_sales_profit_trend(mo_df), width="stretch")
    with c2:
        cat_df = category_performance(filtered_df)
        st.plotly_chart(plot_category_donut(cat_df, metric="Sales"), width="stretch")

    st.subheader("Automated Business Insights")
    insights = generate_business_insights(filtered_df)
    _render_insights_grid(insights)

    with st.expander("Project & Dataset Metadata", expanded=False):
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Source File", load_result.source_label)
        m2.metric("Detected Encoding", load_result.encoding_used)
        m3.metric("Cleaned Rows", f"{cleaning_report.rows_after:,}")
        m4.metric(
            "Date Coverage",
            f"{filtered_df['Order Date'].min().strftime('%Y-%m-%d')} to {filtered_df['Order Date'].max().strftime('%Y-%m-%d')}",
        )
        st.write(
            "This dashboard analyzes order-level retail transactions across categories, customer segments, "
            "and geographic regions to identify revenue drivers, margin leaks, and discount impacts."
        )


def _render_sales_page(filtered_df: pd.DataFrame) -> None:
    st.title("Sales Analysis")
    st.markdown(
        '<p class="section-subtitle">Revenue trends across months, weeks, years, categories, and sub-categories.</p>',
        unsafe_allow_html=True,
    )
    kpis = calculate_kpis(filtered_df)
    _render_kpi_row(kpis)
    st.markdown("")

    if filtered_df.empty:
        st.warning("No records match the current filters.")
        return

    mo_df = monthly_performance(filtered_df)
    yr_df = yearly_performance(filtered_df)
    wk_df = weekly_performance(filtered_df)
    cat_df = category_performance(filtered_df)
    sub_df = subcategory_performance(filtered_df)

    col_left, col_right = st.columns([1.4, 1])
    with col_left:
        st.plotly_chart(plot_monthly_sales_profit_trend(mo_df), width="stretch")
    with col_right:
        st.plotly_chart(plot_yearly_comparison(yr_df), width="stretch")

    col_w, col_c = st.columns([1.4, 1])
    with col_w:
        st.plotly_chart(plot_weekly_sales_trend(wk_df), width="stretch")
    with col_c:
        st.plotly_chart(plot_category_bar(cat_df, metric="Sales"), width="stretch")

    st.plotly_chart(
        plot_horizontal_bar(
            sub_df,
            label_col="Sub-Category",
            value_col="Sales",
            title="Sales by Sub-Category",
            xaxis_title="Sales (USD)",
            height=480,
        ),
        width="stretch",
    )

    with st.expander("Yearly Sales Performance Table"):
        st.dataframe(yr_df, width="stretch", hide_index=True, column_config=_format_currency_columns(yr_df))


def _render_profit_page(filtered_df: pd.DataFrame) -> None:
    st.title("Profit Analysis")
    st.markdown(
        '<p class="section-subtitle">Profitability trends, regional & category margins, discount effects, and loss-making items.</p>',
        unsafe_allow_html=True,
    )
    kpis = calculate_kpis(filtered_df)

    if filtered_df.empty:
        _render_kpi_row(kpis)
        st.warning("No records match the current filters.")
        return

    prod_df = product_performance(filtered_df)
    loss_count = int((prod_df["Profit"] < 0).sum())
    corr_val, disc_bands = discount_profit_analysis(filtered_df)

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        _render_kpi_card(
            "Total Profit",
            f"${kpis.total_profit:,.2f}",
            f"From ${kpis.total_sales:,.2f} sales",
            variant="profit-pos" if kpis.total_profit >= 0 else "profit-neg",
        )
    with c2:
        _render_kpi_card("Overall Profit Margin", f"{kpis.profit_margin_pct:.2f}%", "Net profit / sales")
    with c3:
        _render_kpi_card(
            "Loss-Making Products",
            f"{loss_count:,}",
            f"Out of {len(prod_df):,} products",
            variant="profit-neg" if loss_count > 0 else "profit-pos",
        )
    with c4:
        corr_str = f"{corr_val:.3f}" if corr_val is not None else "N/A"
        _render_kpi_card("Discount-Profit Corr.", corr_str, "Pearson correlation coefficient")

    st.markdown("")
    mo_df = monthly_performance(filtered_df)
    cat_df = category_performance(filtered_df)
    reg_df = region_performance(filtered_df)

    r1_c1, r1_c2 = st.columns([1.3, 1])
    with r1_c1:
        st.plotly_chart(plot_monthly_profit_trend(mo_df), width="stretch")
    with r1_c2:
        st.plotly_chart(plot_category_bar(cat_df, metric="Profit"), width="stretch")

    r2_c1, r2_c2 = st.columns(2)
    with r2_c1:
        st.plotly_chart(plot_region_comparison(reg_df), width="stretch")
    with r2_c2:
        st.plotly_chart(plot_discount_band_margin(disc_bands), width="stretch")

    st.plotly_chart(plot_discount_profit_scatter(filtered_df), width="stretch")

    p1, p2 = st.columns(2)
    top_prof = top_profitable_products(filtered_df, 10)
    least_prof = least_profitable_products(filtered_df, 10)
    with p1:
        st.plotly_chart(
            plot_horizontal_bar(
                top_prof,
                label_col="Product Name",
                value_col="Profit",
                title="Top 10 Most Profitable Products",
                xaxis_title="Profit (USD)",
                color_by_sign=True,
                height=420,
            ),
            width="stretch",
        )
    with p2:
        st.plotly_chart(
            plot_horizontal_bar(
                least_prof,
                label_col="Product Name",
                value_col="Profit",
                title="Bottom 10 Least Profitable / Loss-Making Products",
                xaxis_title="Profit (USD)",
                color_by_sign=True,
                height=420,
            ),
            width="stretch",
        )


def _render_product_page(filtered_df: pd.DataFrame) -> None:
    st.title("Product Analysis")
    st.markdown(
        '<p class="section-subtitle">Top and bottom performing products, unit volumes, and category comparisons.</p>',
        unsafe_allow_html=True,
    )
    if filtered_df.empty:
        st.warning("No records match the current filters.")
        return

    top10 = top_products_by_sales(filtered_df, 10)
    bottom10 = bottom_products_by_sales(filtered_df, 10)
    prod_df = product_performance(filtered_df)
    top_qty = prod_df.sort_values("Quantity", ascending=False).head(10)
    sub_df = subcategory_performance(filtered_df)

    c1, c2 = st.columns(2)
    with c1:
        st.plotly_chart(
            plot_horizontal_bar(
                top10,
                label_col="Product Name",
                value_col="Sales",
                title="Top 10 Products by Sales",
                xaxis_title="Sales (USD)",
                height=430,
            ),
            width="stretch",
        )
    with c2:
        st.plotly_chart(
            plot_horizontal_bar(
                bottom10,
                label_col="Product Name",
                value_col="Sales",
                title="Bottom 10 Products by Sales",
                xaxis_title="Sales (USD)",
                height=430,
            ),
            width="stretch",
        )

    c3, c4 = st.columns(2)
    with c3:
        st.plotly_chart(
            plot_horizontal_bar(
                top_qty,
                label_col="Product Name",
                value_col="Quantity",
                title="Top 10 Products by Quantity Sold",
                xaxis_title="Units Sold",
                height=420,
                is_currency=False,
            ),
            width="stretch",
        )
    with c4:
        st.plotly_chart(
            plot_horizontal_bar(
                sub_df,
                label_col="Sub-Category",
                value_col="Profit",
                title="Profit by Sub-Category",
                xaxis_title="Profit (USD)",
                color_by_sign=True,
                height=420,
            ),
            width="stretch",
        )

    st.subheader("Product Performance Summary")
    st.dataframe(prod_df, width="stretch", hide_index=True, column_config=_format_currency_columns(prod_df))


def _render_customer_page(filtered_df: pd.DataFrame) -> None:
    st.title("Customer Analysis")
    st.markdown(
        '<p class="section-subtitle">Segment performance, top revenue contributors, and repeat purchase behavior.</p>',
        unsafe_allow_html=True,
    )
    if filtered_df.empty:
        st.warning("No records match the current filters.")
        return

    seg_df = segment_performance(filtered_df)
    top_cust_df = top_customers(filtered_df, 10)
    repeat_metrics, repeat_df = customer_repeat_analysis(filtered_df)

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        _render_kpi_card("Unique Customers", f"{repeat_metrics['total_customers']:,}", "Active buyers")
    with c2:
        _render_kpi_card("Repeat Customers", f"{repeat_metrics['repeat_customers']:,}", "2+ distinct orders", variant="profit-pos")
    with c3:
        _render_kpi_card("Repeat Order Rate", f"{repeat_metrics['repeat_rate_pct']:.1f}%", "Share of returning buyers")
    with c4:
        _render_kpi_card("Avg Orders / Customer", f"{repeat_metrics['avg_orders_per_customer']:.2f}", "Order frequency")

    st.markdown("")
    col_a, col_b = st.columns([1.25, 1])
    with col_a:
        st.plotly_chart(plot_segment_performance(seg_df), width="stretch")
    with col_b:
        st.plotly_chart(plot_repeat_customers_donut(repeat_df), width="stretch")

    st.plotly_chart(
        plot_horizontal_bar(
            top_cust_df,
            label_col="Customer Name",
            value_col="Sales",
            title="Top 10 Customers by Sales",
            xaxis_title="Sales (USD)",
            height=420,
        ),
        width="stretch",
    )

    tab1, tab2 = st.tabs(["Segment Breakdown", "Top Customers Table"])
    with tab1:
        st.dataframe(seg_df, width="stretch", hide_index=True, column_config=_format_currency_columns(seg_df))
    with tab2:
        st.dataframe(top_cust_df, width="stretch", hide_index=True, column_config=_format_currency_columns(top_cust_df))


def _render_regional_page(filtered_df: pd.DataFrame) -> None:
    st.title("Regional Analysis")
    st.markdown(
        '<p class="section-subtitle">Geographic sales and profit breakdown across regions and states.</p>',
        unsafe_allow_html=True,
    )
    if filtered_df.empty:
        st.warning("No records match the current filters.")
        return

    reg_df = region_performance(filtered_df)
    st_df = state_performance(filtered_df)
    best_reg = reg_df.sort_values("Sales", ascending=False).iloc[0]
    worst_reg = reg_df.sort_values("Sales", ascending=True).iloc[0]
    best_profit_reg = reg_df.sort_values("Profit", ascending=False).iloc[0]

    k1, k2, k3 = st.columns(3)
    with k1:
        _render_kpi_card(
            "Top Region (Sales)",
            str(best_reg["Region"]),
            f"${best_reg['Sales']:,.2f} ({best_reg['Sales Share (%)']:.1f}% share)",
        )
    with k2:
        _render_kpi_card(
            "Top Region (Profit)",
            str(best_profit_reg["Region"]),
            f"${best_profit_reg['Profit']:,.2f} ({best_profit_reg['Profit Margin (%)']:.1f}% margin)",
            variant="profit-pos",
        )
    with k3:
        _render_kpi_card(
            "Lowest Region (Sales)",
            str(worst_reg["Region"]),
            f"${worst_reg['Sales']:,.2f} | Profit ${worst_reg['Profit']:,.2f}",
        )

    st.markdown("")
    col_l, col_r = st.columns(2)
    with col_l:
        st.plotly_chart(plot_region_comparison(reg_df), width="stretch")
    with col_r:
        heat_metric = st.radio("Heatmap Metric", ["Sales", "Profit"], horizontal=True, key="heatmap_metric")
        pivot_df = category_region_matrix(filtered_df, metric=heat_metric)
        st.plotly_chart(plot_category_region_heatmap(pivot_df, metric=heat_metric), width="stretch")

    s1, s2 = st.columns(2)
    with s1:
        st.plotly_chart(
            plot_horizontal_bar(
                st_df.head(15),
                label_col="State",
                value_col="Sales",
                title="Top 15 States by Sales",
                xaxis_title="Sales (USD)",
                height=460,
            ),
            width="stretch",
        )
    with s2:
        st.plotly_chart(
            plot_horizontal_bar(
                st_df.sort_values("Profit", ascending=False).head(15),
                label_col="State",
                value_col="Profit",
                title="Top 15 States by Profit",
                xaxis_title="Profit (USD)",
                color_by_sign=True,
                height=460,
            ),
            width="stretch",
        )

    with st.expander("Full Regional & State Performance Tables"):
        st.markdown("**Region Summary**")
        st.dataframe(reg_df, width="stretch", hide_index=True, column_config=_format_currency_columns(reg_df))
        st.markdown("**State Summary**")
        st.dataframe(st_df, width="stretch", hide_index=True, column_config=_format_currency_columns(st_df))


def _render_data_explorer_page(
    cleaned_df: pd.DataFrame,
    filtered_df: pd.DataFrame,
    load_result: LoadResult,
    cleaning_report: CleaningReport,
) -> None:
    st.title("Data Explorer & Cleaning Report")
    st.markdown(
        '<p class="section-subtitle">Inspect data quality diagnostics, search filtered records, and export datasets or reports.</p>',
        unsafe_allow_html=True,
    )

    tab_clean, tab_explore, tab_export = st.tabs(
        ["Data Cleaning Summary", "Interactive Dataset Explorer", "Downloads & Exports"]
    )

    with tab_clean:
        st.subheader("Before vs. After Cleaning Summary")
        summary_df = cleaning_summary_table(cleaning_report)
        st.dataframe(summary_df, width="stretch", hide_index=True)

        st.markdown("**Cleaning Actions Applied**")
        for action in cleaning_report.actions_taken:
            st.markdown(f"- {action}")

        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Missing Values Report**")
            all_cols = sorted(set(cleaning_report.missing_before) | set(cleaning_report.missing_after))
            if all_cols:
                miss_df = pd.DataFrame(
                    [
                        {
                            "Column": col,
                            "Missing Before": cleaning_report.missing_before.get(col, 0),
                            "Missing After": cleaning_report.missing_after.get(col, 0),
                        }
                        for col in all_cols
                    ]
                )
                st.dataframe(miss_df, width="stretch", hide_index=True)
            else:
                st.success("No missing values detected in any column before or after cleaning.")

        with c2:
            st.markdown("**Data Types (Before vs. After)**")
            dtype_cols = sorted(cleaning_report.dtypes_after.keys())
            dtype_df = pd.DataFrame(
                [
                    {
                        "Column": col,
                        "Original Dtype": cleaning_report.dtypes_before.get(col, "Derived"),
                        "Cleaned Dtype": cleaning_report.dtypes_after[col],
                    }
                    for col in dtype_cols
                ]
            )
            st.dataframe(dtype_df, width="stretch", hide_index=True)

        st.markdown("**Invalid / Anomalous Record Checks**")
        inv_df = pd.DataFrame(
            [
                {"Check": check_name, "Flagged Rows": count}
                for check_name, count in cleaning_report.invalid_records_summary.items()
            ]
        )
        st.dataframe(inv_df, width="stretch", hide_index=True)
        if not cleaning_report.invalid_records_sample.empty:
            with st.expander("View Flagged Anomalous Records"):
                st.dataframe(cleaning_report.invalid_records_sample.head(200), width="stretch", hide_index=True)

    with tab_explore:
        st.subheader("Search & Preview Filtered Dataset")
        col_s1, col_s2 = st.columns([1.6, 1])
        with col_s1:
            search_query = st.text_input(
                "Search records (Order ID, Customer Name, Product Name, City, State)",
                placeholder="Type keyword to filter rows...",
            ).strip()
        with col_s2:
            max_rows = st.slider("Max rows to preview", min_value=25, max_value=1000, value=200, step=25)

        all_columns = filtered_df.columns.tolist()
        default_preview_cols = [
            c
            for c in [
                "Order ID",
                "Order Date",
                "Ship Mode",
                "Customer Name",
                "Segment",
                "Region",
                "State",
                "Category",
                "Sub-Category",
                "Product Name",
                "Sales",
                "Quantity",
                "Discount",
                "Profit",
            ]
            if c in all_columns
        ]
        selected_cols = st.multiselect("Columns to display", options=all_columns, default=default_preview_cols)

        view_df = filtered_df.copy()
        if search_query:
            search_cols = [
                c
                for c in ("Order ID", "Customer Name", "Product Name", "City", "State", "Sub-Category")
                if c in view_df.columns
            ]
            if search_cols:
                pattern_mask = pd.Series(False, index=view_df.index)
                for col in search_cols:
                    pattern_mask |= view_df[col].astype(str).str.contains(
                        search_query, case=False, na=False, regex=False
                    )
                view_df = view_df.loc[pattern_mask]

        st.caption(f"Showing {min(len(view_df), max_rows):,} of {len(view_df):,} matching filtered rows.")
        if selected_cols:
            st.dataframe(view_df[selected_cols].head(max_rows), width="stretch", hide_index=True)
        else:
            st.info("Select at least one column to display the dataset preview.")

    with tab_export:
        st.subheader("Download Data & Analytical Reports")
        e1, e2, e3 = st.columns(3)

        with e1:
            st.markdown("**Cleaned Full Dataset**")
            st.caption(f"{len(cleaned_df):,} cleaned rows ready for downstream use.")
            st.download_button(
                label="Download Cleaned CSV",
                data=cleaned_df.to_csv(index=False).encode("utf-8"),
                file_name="cleaned_superstore_sales.csv",
                mime="text/csv",
                width="stretch",
            )

        with e2:
            st.markdown("**Filtered Dataset**")
            st.caption(f"{len(filtered_df):,} rows matching active sidebar filters.")
            st.download_button(
                label="Download Filtered CSV",
                data=filtered_df.to_csv(index=False).encode("utf-8"),
                file_name="filtered_superstore_sales.csv",
                mime="text/csv",
                disabled=filtered_df.empty,
                width="stretch",
            )

        with e3:
            st.markdown("**Executive Summary Report**")
            st.caption("Markdown report with KPIs, breakdowns, and automated insights.")
            insights = generate_business_insights(filtered_df)
            report_md = build_text_summary_report(filtered_df, load_result.source_label, insights=insights)
            st.download_button(
                label="Download Summary Report (.md)",
                data=report_md.encode("utf-8"),
                file_name="sales_analysis_summary_report.md",
                mime="text/markdown",
                width="stretch",
            )

        st.markdown("---")
        st.markdown("**Key Aggregated Tables & Static Chart Export**")
        a1, a2, a3, a4 = st.columns(4)
        cat_export = category_performance(filtered_df)
        reg_export = region_performance(filtered_df)
        prod_export = product_performance(filtered_df)

        with a1:
            st.download_button(
                label="Category Summary CSV",
                data=cat_export.to_csv(index=False).encode("utf-8"),
                file_name="category_performance.csv",
                mime="text/csv",
                disabled=cat_export.empty,
                width="stretch",
            )
        with a2:
            st.download_button(
                label="Region Summary CSV",
                data=reg_export.to_csv(index=False).encode("utf-8"),
                file_name="region_performance.csv",
                mime="text/csv",
                disabled=reg_export.empty,
                width="stretch",
            )
        with a3:
            st.download_button(
                label="Product Summary CSV",
                data=prod_export.to_csv(index=False).encode("utf-8"),
                file_name="product_performance.csv",
                mime="text/csv",
                disabled=prod_export.empty,
                width="stretch",
            )
        with a4:
            png_bytes = _cached_static_png(cat_export, reg_export)
            st.download_button(
                label="Static Summary Chart (.png)",
                data=png_bytes,
                file_name="sales_overview_summary.png",
                mime="image/png",
                width="stretch",
            )


def main() -> None:
    """Application entrypoint."""
    st.sidebar.title("Sales Analytics")
    st.sidebar.caption("Portfolio Business Intelligence App")

    resolved = _resolve_active_dataset()
    if resolved is None:
        _render_missing_dataset_onboarding()
        return

    load_result, cleaned_df, cleaning_report = resolved

    if load_result.is_demo:
        banner_col, btn_col = st.columns([4, 1])
        with banner_col:
            st.warning(
                "**DEMONSTRATION MODE:** Synthetic sample data is currently loaded for UI preview only — "
                "these numbers do not represent real business performance."
            )
        with btn_col:
            if st.button("Exit Demo Mode"):
                st.session_state["use_demo"] = False
                st.rerun()

    st.sidebar.success(
        f"Loaded: **{load_result.source_label}**\n\n"
        f"Rows: `{len(cleaned_df):,}` | Encoding: `{load_result.encoding_used}`"
    )

    st.sidebar.markdown("---")
    st.sidebar.markdown("### 2. Navigation")
    active_page = st.sidebar.radio("Go to Section", NAV_SECTIONS, label_visibility="collapsed")

    source_key = f"{load_result.source_label}_{len(cleaned_df)}_{load_result.is_demo}"
    filtered_df = _render_sidebar_filters(cleaned_df, source_key=source_key)
    st.sidebar.caption(f"Active rows after filters: **{len(filtered_df):,}** / {len(cleaned_df):,}")

    if active_page == "Home / Overview":
        _render_overview_page(filtered_df, load_result, cleaning_report)
    elif active_page == "Sales Analysis":
        _render_sales_page(filtered_df)
    elif active_page == "Profit Analysis":
        _render_profit_page(filtered_df)
    elif active_page == "Product Analysis":
        _render_product_page(filtered_df)
    elif active_page == "Customer Analysis":
        _render_customer_page(filtered_df)
    elif active_page == "Regional Analysis":
        _render_regional_page(filtered_df)
    elif active_page == "Data Explorer":
        _render_data_explorer_page(cleaned_df, filtered_df, load_result, cleaning_report)


if __name__ == "__main__":
    main()
