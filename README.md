# Sales Data Analysis & Interactive Dashboard

An end-to-end Python data analytics project and interactive Streamlit dashboard built for exploring retail sales, profitability, product performance, customer behavior, and regional trends using the **Sample Superstore** dataset.

---

## Project Overview

This project transforms raw retail order records into an interactive business intelligence application. It combines modular data ingestion, automated data cleaning with before-and-after diagnostics, exploratory data analysis (EDA), dynamic Plotly visualizations, automated business insights, and exportable reports.

## Problem Statement

Retail businesses collect thousands of line-item transactions across categories, customer segments, discount tiers, and geographic regions. Without structured cleaning and interactive analysis, decision-makers struggle to pinpoint which product lines drive revenue, where heavy discounting erodes profit margins, and which regions or customer segments require strategic focus.

## Project Objectives

- Build a resilient data loading pipeline supporting automatic local CSV discovery, browser uploads, encoding fallbacks, and strict schema validation.
- Implement a transparent data cleaning workflow that preserves valid business records, flags anomalies, and reports before-and-after quality metrics.
- Perform comprehensive exploratory data analysis across time periods, categories, products, customers, discounts, and regions.
- Deliver a clean, responsive Streamlit dashboard with global cross-filtering, automated data-driven insights, and exportable reports.

## Features

- **Flexible Dataset Handling**: Automatically loads `data/Sample - Superstore.csv` if present, supports CSV uploads via the sidebar, handles common encodings (`utf-8`, `utf-8-sig`, `cp1252`, `latin1`, `iso-8859-1`), and provides an explicit, clearly labelled synthetic demo mode for UI exploration when the real CSV is not yet placed.
- **Data Cleaning & Quality Diagnostics**: Detects duplicate rows, converts dates and currency/numeric strings, imputes missing categorical labels safely, flags anomalous records (such as negative sales, out-of-range discounts, or `Ship Date < Order Date`), and presents a before-and-after cleaning summary.
- **7 Dashboard Sections**:
  - **Home / Overview**: Executive KPIs (Total Sales, Total Profit, Total Orders, Total Quantity, Average Order Value), monthly trend, category share, and automated insights.
  - **Sales Analysis**: Monthly, weekly, and yearly trends with YoY growth, category comparison, and sub-category breakdown.
  - **Profit Analysis**: Monthly profit bars, category/regional profit, discount-tier margin analysis, discount vs. profit scatter plot, and top/bottom profitable products.
  - **Product Analysis**: Top 10 and bottom 10 products by sales, top products by units sold, sub-category profit, and full product summary table.
  - **Customer Analysis**: Segment revenue/profit share, top 10 customers, and repeat vs. one-time customer analysis.
  - **Regional Analysis**: Top/lowest region highlights, Category × Region heatmap (Sales/Profit toggle), and top states by sales and profit.
  - **Data Explorer**: Cleaning report, keyword search, column selector, and export center.
- **Global Sidebar Filters**: Dynamically filter all KPIs, charts, insights, and exports by Order Date range, Region, Category, Customer Segment, and Ship Mode.
- **Automated Business Insights**: Dynamically computes plain-English findings directly from the active filtered dataset without hardcoded values.
- **Export Capabilities**: Download the cleaned CSV, filtered CSV, Markdown executive summary report, aggregated summary CSVs, and a static Matplotlib/Seaborn overview PNG.

## Technologies Used

- **Language**: Python 3.13
- **Data Manipulation**: Pandas, NumPy
- **Visualization**: Plotly (interactive charts), Matplotlib & Seaborn (static chart export)
- **Web Framework**: Streamlit
- **Testing**: Pytest
- **Version Control**: Git & GitHub

## Project Folder Structure

```text
Sales-Data-Analysis/
├── .streamlit/
│   └── config.toml
├── data/
│   └── Sample - Superstore.csv      # Place the real dataset here
├── src/
│   ├── __init__.py
│   ├── data_loader.py               # CSV loading, encoding fallback, validation, demo generator
│   ├── data_cleaning.py             # Cleaning pipeline, anomaly detection, before/after report
│   ├── analysis.py                  # Filtering, KPIs, EDA aggregations, automated insights
│   └── visualizations.py            # Interactive Plotly charts & static Matplotlib/Seaborn export
├── dashboard/
│   └── app.py                       # Main Streamlit dashboard application
├── screenshots/                     # Save dashboard screenshots here
├── tests/
│   └── test_analysis.py             # Automated pytest test suite
├── requirements.txt
├── README.md
├── .gitignore
└── LICENSE
```

## Dataset Information & Setup

This project is designed for the standard **Sample Superstore Sales Dataset** (commonly distributed on Kaggle and Tableau Public).

**Required Columns:**
`Order ID`, `Order Date`, `Ship Date`, `Ship Mode`, `Customer ID`, `Customer Name`, `Segment`, `State`, `Region`, `Category`, `Sub-Category`, `Product Name`, `Sales`, `Quantity`, `Discount`, `Profit`

**Optional Columns Supported:**
`Row ID`, `Country`, `City`, `Postal Code`, `Product ID`

To use the real dataset:
1. Download `Sample - Superstore.csv`.
2. Place it inside the `data/` directory as `data/Sample - Superstore.csv`.
3. Alternatively, upload any compatible Superstore CSV directly through the dashboard sidebar.

> **Note:** If `data/Sample - Superstore.csv` is not present, the application displays setup instructions and offers an optional **Load Demo Dataset (Synthetic)** button for testing the UI. It never silently substitutes synthetic data for real business records.

## Installation Instructions

1. **Clone the repository**
   ```bash
   git clone https://github.com/<your-username>/Sales-Data-Analysis.git
   cd Sales-Data-Analysis
   ```

2. **Create and activate a virtual environment**
   - On Windows (PowerShell):
     ```powershell
     python -m venv .venv
     .\.venv\Scripts\Activate.ps1
     ```
   - On macOS / Linux:
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

## How to Run the Project

1. **Launch the Streamlit dashboard** (from the project root directory):
   ```bash
   python -m streamlit run dashboard/app.py
   ```
   Open the local URL shown in the terminal (typically `http://localhost:8501`).

2. **Run automated tests**:
   ```bash
   pytest -v
   ```

## Dashboard Screenshots

### Home / Overview
![Home Overview Dashboard](screenshots/Screenshot%202026-12-10%20111720_edited.png)

### Sales Analysis
![Sales Analysis Dashboard](screenshots/Screenshot%202026-12-10%20111924_edited.png)

### Profit Analysis
![Profit Analysis Dashboard](screenshots/Screenshot%202026-12-10%20112047_edited.png)

## Key Business Insights

All insights in the **Home / Overview** page and downloadable **Summary Report (`.md`)** are calculated dynamically from the loaded and filtered dataset. Specifically, the engine evaluates:
- Which product category leads total revenue and profit margin.
- Which regions generate the highest and lowest profits.
- How many products are loss-making and which item has the largest negative profit.
- Year-over-year revenue growth and peak monthly sales periods.
- Pearson correlation between discount rates and profit, plus average profit across discount tiers (`0%`, `1%–15%`, `16%–30%`, `>30%`).
- Which customer segment contributes the largest share of sales and the overall repeat-order rate.

## Future Improvements

- Add cohort retention and customer lifetime value (CLV) analysis.
- Incorporate time-series forecasting (e.g., seasonal decomposition or Prophet/ARIMA) for next-quarter revenue projections.
- Add US choropleth state map visualization using state abbreviations.
- Support optional SQLite persistence for querying historical snapshots via SQL.

## Author

- **Name**: [Your Name]
- **GitHub**: [https://github.com/your-username](https://github.com/your-username)
- **LinkedIn**: [https://www.linkedin.com/in/your-profile](https://www.linkedin.com/in/your-profile)
