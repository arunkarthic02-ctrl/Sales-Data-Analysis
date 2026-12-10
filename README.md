# 📊 Sales Data Analysis & Interactive Dashboard

[![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.40%2B-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Plotly](https://img.shields.io/badge/Plotly-Interactive%20Charts-3F4F75?logo=plotly&logoColor=white)](https://plotly.com/)
[![Pytest](https://img.shields.io/badge/Tests-Pytest-0A9EDC?logo=pytest&logoColor=white)](https://docs.pytest.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

An end-to-end **Python Data Analytics & Business Intelligence** project built with **Pandas**, **NumPy**, **Plotly**, **Matplotlib/Seaborn**, and **Streamlit**. Designed to clean, validate, analyze, and visualize retail order data from a **Sample Superstore** CSV dataset through a multi-page interactive dashboard.

---

## 📌 Project Overview

Retail teams track thousands of order line items across regions, product categories, customer segments, and discount levels. Raw CSV exports often contain mixed encodings, inconsistent formatting, duplicates, or anomalous records that make manual spreadsheet reporting slow and error-prone.

This project provides a modular analytics pipeline and a clean Streamlit web interface that:
- Automatically detects or accepts uploaded Superstore-compatible CSV files.
- Cleans and validates records with a transparent before-and-after quality report.
- Computes core KPIs, time-series trends, profitability breakdowns, customer repeat behavior, and discount impact analyses.
- Dynamically generates plain-English business insights and exportable reports directly from the active filtered data.

---

## 🎯 Project Objectives

- Build a **reproducible, modular Python analytics codebase** separating data ingestion, cleaning, statistical analysis, visualization, and UI layers.
- Ensure **data integrity** by handling encoding fallbacks, validating required columns, preserving valid records, and flagging anomalies without silently fabricating business data.
- Deliver an **interactive, portfolio-ready BI dashboard** with global cross-filtering across 7 focused analytical views.
- Verify core loading, cleaning, calculation, and filtering logic with **automated `pytest` unit tests**.

---

## ✨ Key Features

- **Flexible & Safe Dataset Loading**
  - Auto-loads `data/Sample - Superstore.csv` if placed locally, or accepts drag-and-drop CSV uploads from the sidebar.
  - Automatically handles common CSV encodings (`utf-8`, `utf-8-sig`, `cp1252`, `latin1`, `iso-8859-1`), normalizes header casing/whitespace, and validates required columns before analysis.
  - Includes an optional, clearly labelled **Load Demo Dataset (Synthetic)** mode for previewing the UI when no real CSV is loaded.
- **Automated Data Cleaning & Quality Diagnostics**
  - Detects and removes exact duplicate rows, parses `Order Date` and `Ship Date` (`datetime64`), and converts currency/percent-formatted `Sales`, `Profit`, `Discount`, and `Quantity` strings into numeric types.
  - Safely imputes missing categorical fields (`"Unknown"`), missing `Discount` (`0.0`), and missing `Quantity` (median), while flagging anomalies (`Ship Date < Order Date`, non-positive sales/quantity, out-of-range discounts) in a before-and-after report.
- **7-Section Interactive Dashboard**
  1. **Home / Overview**: Executive KPI cards, monthly sales & profit trend, category revenue donut chart, automated business insights, and dataset metadata.
  2. **Sales Analysis**: Monthly, weekly, and yearly trends with YoY growth table, category revenue comparison, and sub-category breakdown.
  3. **Profit Analysis**: Monthly profit bars, category and regional profit comparisons, discount-tier margin breakdown, discount vs. profit scatter plot, and top/bottom profitable products.
  4. **Product Analysis**: Top 10 and Bottom 10 products by sales, top 10 products by quantity sold, sub-category profit chart, and searchable summary table.
  5. **Customer Analysis**: Unique & repeat customer KPIs, customer segment performance, one-time vs. repeat buyer share, and top 10 customers by revenue.
  6. **Regional Analysis**: Top and lowest region highlights, regional sales/profit comparison, interactive Category × Region heatmap (`Sales` / `Profit` toggle), and top 15 states by sales and profit.
  7. **Data Explorer**: Before-and-after cleaning summary, missing-value & dtype comparison, anomalous record viewer, keyword search, column selector, and export center.
- **Global Sidebar Filters**: Dynamically filter all KPIs, charts, insights, and exports by **Order Date Range**, **Region**, **Category**, **Segment**, and **Ship Mode**.
- **One-Click Exports**: Download the cleaned CSV, filtered CSV, Markdown executive summary report (`.md`), Category/Region/Product summary CSVs, and a static Matplotlib/Seaborn overview chart (`.png`).

---

## 🖼️ Dashboard Screenshots

### Home / Overview
![Home Overview Dashboard](screenshots/Screenshot%202026-12-10%20111720_edited.png)

### Sales Analysis
![Sales Analysis Dashboard](screenshots/Screenshot%202026-12-10%20111924_edited.png)

### Profit Analysis
![Profit Analysis Dashboard](screenshots/Screenshot%202026-12-10%20112047_edited.png)

---

## 🛠️ Technologies Used

| Category | Tools & Libraries |
| :--- | :--- |
| **Programming Language** | Python 3.13 |
| **Data Processing** | Pandas, NumPy |
| **Interactive Visualization** | Plotly |
| **Static Chart Export** | Matplotlib, Seaborn |
| **Web Dashboard Framework** | Streamlit |
| **Automated Testing** | Pytest |
| **Version Control** | Git & GitHub |

---

## 📁 Project Folder Structure

```text
Sales-Data-Analysis/
├── .streamlit/
│   └── config.toml                                 # Streamlit light analytics theme config
├── dashboard/
│   └── app.py                                      # Main Streamlit multi-page dashboard app
├── data/                                           # Local CSV directory (gitignored; add your CSV here)
├── screenshots/
│   ├── Screenshot 2026-12-10 111720_edited.png
│   ├── Screenshot 2026-12-10 111924_edited.png
│   └── Screenshot 2026-12-10 112047_edited.png
├── src/
│   ├── __init__.py
│   ├── data_loader.py                              # CSV loading, encoding fallback, schema validation
│   ├── data_cleaning.py                            # Cleaning pipeline, anomaly checks, summary report
│   ├── analysis.py                                 # Filtering, KPIs, EDA aggregations, insights engine
│   └── visualizations.py                           # Plotly interactive charts & static PNG generator
├── tests/
│   └── test_analysis.py                            # Automated pytest suite (8 unit & integration tests)
├── .gitignore
├── LICENSE
├── README.md
└── requirements.txt
```

---

## ⚙️ Installation and Setup Instructions

1. **Clone the repository**
   ```bash
   git clone https://github.com/<your-username>/Sales-Data-Analysis.git
   cd Sales-Data-Analysis
   ```

2. **Create and activate a virtual environment**
   - **Windows (PowerShell):**
     ```powershell
     python -m venv .venv
     .\.venv\Scripts\Activate.ps1
     ```
   - **macOS / Linux:**
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```

3. **Install required Python packages**
   ```bash
   pip install -r requirements.txt
   ```

---

## 🚀 How to Run the Application

1. **Launch the Streamlit dashboard** (from the project root directory):
   ```bash
   python -m streamlit run dashboard/app.py
   ```
   Then open the local URL printed in your terminal (typically `http://localhost:8501`).

2. **Run the automated test suite**:
   ```bash
   python -m pytest -v
   ```

---

## 📂 Dataset Information

> **Important:** Because raw datasets are excluded via `.gitignore` (`data/`), you must provide your own compatible **Sample Superstore** CSV dataset. The application never silently substitutes fake data for missing real business records.

### How to Load Your Dataset
- **Option 1 (Automatic Local Load):** Download `Sample - Superstore.csv` (e.g., from Kaggle or Tableau sample datasets) and place it at:
  ```text
  data/Sample - Superstore.csv
  ```
- **Option 2 (Browser Upload):** Start the app and upload any compatible CSV file directly using the **Upload Superstore CSV** control in the sidebar.
- **Option 3 (UI Preview Only):** If no CSV is loaded, you can click **Load Demo Dataset (Synthetic)** on the welcome screen to test the dashboard layout with clearly marked synthetic sample data.

### Required CSV Columns
The validator checks for the following **16 required columns** (whitespace and casing are normalized automatically):

| Column Group | Required Columns |
| :--- | :--- |
| **Order Details** | `Order ID`, `Order Date`, `Ship Date`, `Ship Mode` |
| **Customer & Geography** | `Customer ID`, `Customer Name`, `Segment`, `State`, `Region` |
| **Product Hierarchy** | `Category`, `Sub-Category`, `Product Name` |
| **Financial & Volume Metrics** | `Sales`, `Quantity`, `Discount`, `Profit` |

**Optional Supported Columns:** `Row ID`, `Country`, `City`, `Postal Code`, `Product ID`

---

## 🔍 Data Analysis Performed

All metrics and insights are computed dynamically from the cleaned and filtered dataset in [`src/data_cleaning.py`](src/data_cleaning.py) and [`src/analysis.py`](src/analysis.py):

- **Data Quality & Feature Engineering**: Duplicate detection, missing-value auditing, anomaly flagging (`Ship Date < Order Date`, non-positive sales/quantity, invalid discount bounds), and derived fields (`Order Year`, `Order Month`, `Order Year-Month`, `Order Quarter`, `Shipping Days`, `Profit Margin (%)`).
- **Core Business KPIs**: Total Sales, Total Profit, Profit Margin (%), Total Orders (`Order ID` unique count), Total Quantity Sold, Average Order Value (`Total Sales / Total Orders`), and Unique Customers.
- **Temporal Sales & Profitability**: Monthly sales & profit trajectories, weekly sales area trends, and annual sales comparisons with Year-over-Year (YoY) growth (%).
- **Category & Product Performance**: Revenue share and margin by Category and Sub-Category, Top 10 & Bottom 10 products by sales, Top 10 most profitable vs. least profitable / loss-making products, and Top 10 products by unit volume.
- **Customer & Repeat Purchase Analysis**: Segment-level sales/profit/customer share, Top 10 customers by revenue contribution, average orders per customer, and Repeat Customers (2+ orders) vs. One-Time Customers.
- **Discount Impact Analysis**: Pearson correlation between `Discount` and `Profit`, scatter analysis by category, and profitability grouped into 4 discount bands (`0%`, `1%–15%`, `16%–30%`, `>30%`).
- **Geographic Performance**: Regional sales/profit comparisons, Category × Region performance heatmaps, and Top 15 States by sales and profit.
- **Automated Insights Engine**: Summarizes leading categories, regional profit spread, loss-making product counts, temporal trends, discount-margin impact, and dominant customer segments in plain English.

---

## 🛣️ Future Enhancements

- Add a US choropleth state map visualization using state codes.
- Implement cohort retention and Customer Lifetime Value (CLV) analysis.
- Add time-series forecasting for upcoming quarterly sales trends.
- Support optional SQLite persistence for storing and comparing historical upload snapshots.

---

## 👤 Author

- **GitHub:** [https://github.com/arunkarthic02-ctrl](https://github.com/arunkarthic02-ctrl)
- **GitHub Username:** `arunkarthic02-ctrl`
## 🌐 Live Demo

Try the interactive dashboard here:

[Sales Data Analysis Dashboard](https://sales-data-analysis-y7yaqqbqqvxjxt4paf6cfu.streamlit.app/)
