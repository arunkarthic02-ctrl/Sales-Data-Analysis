"""Interactive Plotly visualizations for the Sales Data Analysis dashboard."""

from __future__ import annotations

import io

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import seaborn as sns

PALETTE = ["#2563EB", "#0D9488", "#F59E0B", "#6366F1", "#EC4899", "#64748B"]
PRIMARY_BLUE = "#2563EB"
PROFIT_TEAL = "#0D9488"
LOSS_RED = "#DC2626"
ACCENT_AMBER = "#D97706"


def _empty_figure(title: str, message: str = "No data available for the current filters.") -> go.Figure:
    """Return a clean placeholder figure when filtered data is empty."""
    fig = go.Figure()
    fig.add_annotation(
        text=message,
        xref="paper",
        yref="paper",
        x=0.5,
        y=0.5,
        showarrow=False,
        font=dict(size=14, color="#64748B"),
    )
    fig.update_layout(
        title=dict(text=title, x=0.01, font=dict(size=16, color="#0F172A")),
        template="plotly_white",
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
        height=360,
        margin=dict(l=24, r=24, t=52, b=24),
    )
    return fig


def _style_figure(
    fig: go.Figure,
    title: str,
    xaxis_title: str | None = None,
    yaxis_title: str | None = None,
    height: int = 400,
    show_legend: bool = True,
) -> go.Figure:
    """Apply consistent typography, spacing, gridlines, and legend styling."""
    fig.update_layout(
        title=dict(text=title, x=0.01, font=dict(size=16, color="#0F172A")),
        template="plotly_white",
        font=dict(family="Inter, Segoe UI, sans-serif", size=12, color="#334155"),
        colorway=PALETTE,
        height=height,
        margin=dict(l=48, r=24, t=56, b=48),
        showlegend=show_legend,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1.0,
            title_text="",
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    if xaxis_title is not None:
        fig.update_xaxes(title_text=xaxis_title, showgrid=False, linecolor="#CBD5E1")
    if yaxis_title is not None:
        fig.update_yaxes(title_text=yaxis_title, gridcolor="#E2E8F0", zerolinecolor="#CBD5E1")
    return fig


def plot_monthly_sales_profit_trend(monthly_df: pd.DataFrame) -> go.Figure:
    """Line chart comparing monthly sales and profit over time."""
    if monthly_df.empty:
        return _empty_figure("Monthly Sales & Profit Trend")

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=monthly_df["Month Start"],
            y=monthly_df["Sales"],
            mode="lines+markers",
            name="Sales",
            line=dict(color=PRIMARY_BLUE, width=2.5),
            marker=dict(size=6),
            hovertemplate="<b>%{x|%b %Y}</b><br>Sales: $%{y:,.2f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=monthly_df["Month Start"],
            y=monthly_df["Profit"],
            mode="lines+markers",
            name="Profit",
            line=dict(color=PROFIT_TEAL, width=2.5),
            marker=dict(size=6),
            hovertemplate="<b>%{x|%b %Y}</b><br>Profit: $%{y:,.2f}<extra></extra>",
        )
    )
    fig.update_layout(hovermode="x unified")
    fig.update_yaxes(tickprefix="$", separatethousands=True)
    return _style_figure(fig, "Monthly Sales & Profit Trend", xaxis_title="Month", yaxis_title="Amount (USD)")


def plot_weekly_sales_trend(weekly_df: pd.DataFrame) -> go.Figure:
    """Time-series line chart showing weekly sales trajectory."""
    if weekly_df.empty:
        return _empty_figure("Weekly Sales Trend")

    fig = px.area(
        weekly_df,
        x="Week Start",
        y="Sales",
        markers=False,
    )
    fig.update_traces(
        line=dict(color=PRIMARY_BLUE, width=2),
        fillcolor="rgba(37, 99, 235, 0.14)",
        hovertemplate="<b>Week of %{x|%Y-%m-%d}</b><br>Sales: $%{y:,.2f}<extra></extra>",
    )
    fig.update_yaxes(tickprefix="$", separatethousands=True)
    return _style_figure(fig, "Weekly Sales Trend", xaxis_title="Week", yaxis_title="Sales (USD)", show_legend=False)


def plot_yearly_comparison(yearly_df: pd.DataFrame) -> go.Figure:
    """Grouped bar chart comparing annual sales and profit."""
    if yearly_df.empty:
        return _empty_figure("Yearly Sales vs. Profit Comparison")

    temp = yearly_df.copy()
    temp["Year"] = temp["Order Year"].astype(str)
    fig = go.Figure(
        data=[
            go.Bar(
                name="Sales",
                x=temp["Year"],
                y=temp["Sales"],
                marker_color=PRIMARY_BLUE,
                hovertemplate="<b>%{x}</b><br>Sales: $%{y:,.2f}<extra></extra>",
            ),
            go.Bar(
                name="Profit",
                x=temp["Year"],
                y=temp["Profit"],
                marker_color=PROFIT_TEAL,
                hovertemplate="<b>%{x}</b><br>Profit: $%{y:,.2f}<extra></extra>",
            ),
        ]
    )
    fig.update_layout(barmode="group")
    fig.update_yaxes(tickprefix="$", separatethousands=True)
    return _style_figure(fig, "Yearly Sales vs. Profit Comparison", xaxis_title="Year", yaxis_title="Amount (USD)")


def plot_monthly_profit_trend(monthly_df: pd.DataFrame) -> go.Figure:
    """Bar/line chart highlighting positive and negative monthly profit."""
    if monthly_df.empty:
        return _empty_figure("Monthly Profit Trend")

    colors = [PROFIT_TEAL if val >= 0 else LOSS_RED for val in monthly_df["Profit"]]
    fig = go.Figure(
        data=[
            go.Bar(
                x=monthly_df["Month Start"],
                y=monthly_df["Profit"],
                marker_color=colors,
                name="Monthly Profit",
                hovertemplate="<b>%{x|%b %Y}</b><br>Profit: $%{y:,.2f}<extra></extra>",
            )
        ]
    )
    fig.update_yaxes(tickprefix="$", separatethousands=True)
    return _style_figure(fig, "Monthly Profit Performance", xaxis_title="Month", yaxis_title="Profit (USD)", show_legend=False)


def plot_category_donut(cat_df: pd.DataFrame, metric: str = "Sales") -> go.Figure:
    """Donut chart showing revenue or profit share by Category."""
    if cat_df.empty:
        return _empty_figure(f"{metric} Share by Category")

    if metric == "Profit" and (cat_df["Profit"] <= 0).any():
        return plot_category_bar(cat_df, metric="Profit")

    fig = px.pie(
        cat_df,
        names="Category",
        values=metric,
        hole=0.52,
        color_discrete_sequence=PALETTE,
    )
    fig.update_traces(
        textposition="inside",
        textinfo="percent+label",
        hovertemplate="<b>%{label}</b><br>" + metric + ": $%{value:,.2f}<br>Share: %{percent}<extra></extra>",
    )
    styled = _style_figure(fig, f"{metric} Share by Category", show_legend=True)
    styled.update_layout(
        margin=dict(l=24, r=24, t=56, b=56),
        legend=dict(orientation="h", yanchor="top", y=-0.06, xanchor="center", x=0.5, title_text=""),
    )
    return styled


def plot_category_bar(cat_df: pd.DataFrame, metric: str = "Sales") -> go.Figure:
    """Bar chart comparing Categories by Sales or Profit."""
    if cat_df.empty:
        return _empty_figure(f"Category {metric}")

    colors = [
        (PROFIT_TEAL if val >= 0 else LOSS_RED) if metric == "Profit" else PRIMARY_BLUE
        for val in cat_df[metric]
    ]
    fig = go.Figure(
        go.Bar(
            x=cat_df["Category"],
            y=cat_df[metric],
            marker_color=colors,
            text=[f"${v:,.0f}" for v in cat_df[metric]],
            textposition="outside",
            cliponaxis=False,
            hovertemplate="<b>%{x}</b><br>" + metric + ": $%{y:,.2f}<extra></extra>",
        )
    )
    max_val = float(cat_df[metric].max())
    min_val = float(cat_df[metric].min())
    y_upper = max_val * 1.15 if max_val > 0 else 10.0
    y_lower = min_val * 1.15 if min_val < 0 else 0.0
    fig.update_yaxes(tickprefix="$", separatethousands=True, range=[y_lower, y_upper])
    return _style_figure(fig, f"{metric} by Category", xaxis_title="Category", yaxis_title=f"{metric} (USD)", show_legend=False)


def plot_horizontal_bar(
    df: pd.DataFrame,
    label_col: str,
    value_col: str,
    title: str,
    xaxis_title: str,
    color_by_sign: bool = False,
    height: int = 420,
    is_currency: bool = True,
) -> go.Figure:
    """Reusable horizontal bar chart for sub-categories, products, states, or customers."""
    if df.empty:
        return _empty_figure(title)

    plot_df = df.sort_values(by=value_col, ascending=True).copy()
    short_labels = plot_df[label_col].astype(str).apply(
        lambda s: s if len(s) <= 40 else s[:37] + "..."
    )

    if color_by_sign:
        colors = [PROFIT_TEAL if v >= 0 else LOSS_RED for v in plot_df[value_col]]
    else:
        colors = PRIMARY_BLUE

    hover_fmt = "$%{x:,.2f}" if is_currency else "%{x:,.0f}"
    y_positions = list(range(len(plot_df)))
    fig = go.Figure(
        go.Bar(
            y=y_positions,
            x=plot_df[value_col],
            orientation="h",
            marker_color=colors,
            customdata=plot_df[label_col],
            hovertemplate="<b>%{customdata}</b><br>" + f"{value_col}: {hover_fmt}<extra></extra>",
        )
    )
    if is_currency:
        fig.update_xaxes(tickprefix="$", separatethousands=True)
    fig.update_xaxes(showgrid=True, gridcolor="#E2E8F0")
    fig.update_yaxes(
        title_text="",
        tickmode="array",
        tickvals=y_positions,
        ticktext=short_labels.tolist(),
        showgrid=False,
    )
    return _style_figure(fig, title, xaxis_title=xaxis_title, yaxis_title=None, height=height, show_legend=False)


def plot_category_region_heatmap(pivot_df: pd.DataFrame, metric: str = "Sales") -> go.Figure:
    """Heatmap comparing Category vs. Region performance."""
    if pivot_df.empty:
        return _empty_figure(f"{metric} Heatmap: Category vs. Region")

    colorscale = "Blues" if metric == "Sales" else "RdYlGn"
    fig = px.imshow(
        pivot_df,
        text_auto="$,.0f",
        aspect="auto",
        color_continuous_scale=colorscale,
        labels=dict(x="Region", y="Category", color=f"{metric} ($)"),
    )
    fig.update_traces(
        hovertemplate="Category: <b>%{y}</b><br>Region: <b>%{x}</b><br>" + metric + ": $%{z:,.2f}<extra></extra>"
    )
    return _style_figure(fig, f"{metric} Heatmap: Category vs. Region", xaxis_title="Region", yaxis_title="Category", height=360, show_legend=False)


def plot_discount_profit_scatter(df: pd.DataFrame) -> go.Figure:
    """Scatter plot illustrating the relationship between Discount and Profit."""
    if df.empty:
        return _empty_figure("Discount vs. Profit Relationship")

    sample_df = df if len(df) <= 3000 else df.sample(n=3000, random_state=42)
    fig = px.scatter(
        sample_df,
        x="Discount",
        y="Profit",
        color="Category",
        hover_data=["Sub-Category", "Sales", "Quantity"],
        color_discrete_sequence=PALETTE,
        opacity=0.68,
    )
    fig.add_hline(y=0, line_dash="dash", line_color="#64748B", line_width=1)
    fig.update_xaxes(tickformat=".0%")
    fig.update_yaxes(tickprefix="$", separatethousands=True)
    return _style_figure(
        fig,
        "Discount vs. Profit Relationship",
        xaxis_title="Discount (%)",
        yaxis_title="Profit (USD)",
        height=420,
    )


def plot_discount_band_margin(disc_df: pd.DataFrame) -> go.Figure:
    """Bar chart showing Profit Margin (%) across discount tiers."""
    if disc_df.empty:
        return _empty_figure("Profit Margin by Discount Tier")

    colors = [PROFIT_TEAL if v >= 0 else LOSS_RED for v in disc_df["Profit Margin (%)"]]
    fig = go.Figure(
        go.Bar(
            x=disc_df["Discount Band"].astype(str),
            y=disc_df["Profit Margin (%)"],
            marker_color=colors,
            text=[f"{v:.1f}%" for v in disc_df["Profit Margin (%)"]],
            textposition="outside",
            hovertemplate="<b>%{x}</b><br>Profit Margin: %{y:.2f}%<extra></extra>",
        )
    )
    fig.update_yaxes(ticksuffix="%")
    return _style_figure(
        fig,
        "Profit Margin (%) by Discount Tier",
        xaxis_title="Discount Tier",
        yaxis_title="Profit Margin (%)",
        show_legend=False,
    )


def plot_segment_performance(seg_df: pd.DataFrame) -> go.Figure:
    """Grouped bar chart comparing Sales and Profit across customer segments."""
    if seg_df.empty:
        return _empty_figure("Customer Segment Performance")

    fig = go.Figure(
        data=[
            go.Bar(
                name="Sales",
                x=seg_df["Segment"],
                y=seg_df["Sales"],
                marker_color=PRIMARY_BLUE,
                hovertemplate="<b>%{x}</b><br>Sales: $%{y:,.2f}<extra></extra>",
            ),
            go.Bar(
                name="Profit",
                x=seg_df["Segment"],
                y=seg_df["Profit"],
                marker_color=PROFIT_TEAL,
                hovertemplate="<b>%{x}</b><br>Profit: $%{y:,.2f}<extra></extra>",
            ),
        ]
    )
    fig.update_layout(barmode="group")
    fig.update_yaxes(tickprefix="$", separatethousands=True)
    return _style_figure(fig, "Sales & Profit by Customer Segment", xaxis_title="Segment", yaxis_title="Amount (USD)")


def plot_repeat_customers_donut(repeat_df: pd.DataFrame) -> go.Figure:
    """Donut chart showing Repeat vs. One-Time customer counts."""
    if repeat_df.empty:
        return _empty_figure("Customer Repeat Order Share")

    fig = px.pie(
        repeat_df,
        names="Order Frequency Group",
        values="Customers",
        hole=0.52,
        color_discrete_sequence=[PROFIT_TEAL, ACCENT_AMBER],
    )
    fig.update_traces(
        textposition="inside",
        textinfo="percent+value",
        hovertemplate="<b>%{label}</b><br>Customers: %{value:,}<br>Share: %{percent}<extra></extra>",
    )
    styled = _style_figure(fig, "One-Time vs. Repeat Customers", show_legend=True)
    styled.update_layout(
        margin=dict(l=24, r=24, t=56, b=56),
        legend=dict(orientation="h", yanchor="top", y=-0.06, xanchor="center", x=0.5, title_text=""),
    )
    return styled


def plot_region_comparison(reg_df: pd.DataFrame) -> go.Figure:
    """Grouped bar chart comparing Sales and Profit across Regions."""
    if reg_df.empty:
        return _empty_figure("Regional Sales & Profit")

    fig = go.Figure(
        data=[
            go.Bar(
                name="Sales",
                x=reg_df["Region"],
                y=reg_df["Sales"],
                marker_color=PRIMARY_BLUE,
                hovertemplate="<b>%{x}</b><br>Sales: $%{y:,.2f}<extra></extra>",
            ),
            go.Bar(
                name="Profit",
                x=reg_df["Region"],
                y=reg_df["Profit"],
                marker_color=PROFIT_TEAL,
                hovertemplate="<b>%{x}</b><br>Profit: $%{y:,.2f}<extra></extra>",
            ),
        ]
    )
    fig.update_layout(barmode="group")
    fig.update_yaxes(tickprefix="$", separatethousands=True)
    return _style_figure(fig, "Sales & Profit by Region", xaxis_title="Region", yaxis_title="Amount (USD)")


def create_static_summary_png(cat_df: pd.DataFrame, reg_df: pd.DataFrame) -> bytes:
    """Render a clean Matplotlib + Seaborn static summary PNG for reporting exports."""
    sns.set_theme(style="whitegrid")
    fig = Figure(figsize=(11, 4.5), dpi=150)
    FigureCanvasAgg(fig)
    ax0 = fig.add_subplot(1, 2, 1)
    ax1 = fig.add_subplot(1, 2, 2)

    if not cat_df.empty:
        sns.barplot(data=cat_df, x="Category", y="Sales", ax=ax0, color=PRIMARY_BLUE)
        ax0.set_title("Sales by Category (USD)", fontsize=12, fontweight="bold")
        ax0.set_xlabel("Category")
        ax0.set_ylabel("Sales ($)")
    else:
        ax0.text(0.5, 0.5, "No Category Data", ha="center", va="center")
        ax0.set_axis_off()

    if not reg_df.empty:
        sns.barplot(data=reg_df, x="Region", y="Profit", ax=ax1, color=PROFIT_TEAL)
        ax1.set_title("Profit by Region (USD)", fontsize=12, fontweight="bold")
        ax1.set_xlabel("Region")
        ax1.set_ylabel("Profit ($)")
    else:
        ax1.text(0.5, 0.5, "No Region Data", ha="center", va="center")
        ax1.set_axis_off()

    fig.tight_layout()
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", bbox_inches="tight")
    buffer.seek(0)
    return buffer.getvalue()
