# Discount and Promotion Impact Analysis

An end-to-end retail data analytics project evaluating the true revenue, volume, and margin impact of promotional campaigns using **Python (Pandas, NumPy, Matplotlib, Seaborn)**, **Oracle SQL**, and **Power BI (Data Model & DAX)**.

![Executive KPI Preview](diagrams/dashboard_preview.png)

---

## 1. Project Overview & Problem Statement

Retailers frequently assume higher discounts automatically yield better sales performance. In practice, deep markdowns can erode net revenue and profit margins, overlapping campaigns can distort attribution, and pulled-forward demand can depress post-campaign sales.

This project analyzes **24,779 raw FY 2025 retail transactions** (`24,644` validated after cleaning) across **6 stores**, **24 products**, **4 categories**, and **8 promotional campaigns** by comparing promotional windows against comparable non-promotional pre-campaign baselines.

Detailed problem context: [documentation/problem_statement.md](documentation/problem_statement.md)

---

## 2. Objectives

- Clean, validate, and audit raw transactional retail data while preserving zero-sales days and statistical outliers.
- Measure campaign-level **Revenue Uplift (%)** and **Quantity Uplift (%)** against matched non-promotional baselines.
- Compare **Before / During / After** promotional trajectories (halo vs. pantry-loading hangover).
- Identify optimal discount tiers, top-performing categories and stores, and overlapping campaign cannibalization.
- Implement a normalized **Oracle Star Schema** with reusable analytical views validated 1-to-1 against Python.
- Design an interactive 4-page **Power BI** semantic model and DAX KPI suite.

---

## 3. Technology Stack

| Layer | Technologies Used |
|---|---|
| **Data Cleaning & EDA** | Python 3.13, Pandas, NumPy, Matplotlib, Seaborn, Jupyter Notebook |
| **Data Warehousing & SQL** | Oracle Database (12c/19c/21c/23ai compatible SQL, CTEs, Window Functions, Views) |
| **SQL-Python Parity Check** | Python `sqlite3` relational mirror (`python/validate_sql_parity.py`) |
| **BI & Visualization** | Power BI Data Model, DAX Measures, JSON Theme, Oracle ODAC Connection Guide |
| **Reporting & Diagrams** | Multi-page automated PDF reports (`PdfPages`) & Star-Schema ER diagram |

---

## 4. Dataset Description

- **Provenance**: Realistic **synthetic FY 2025 retail dataset** generated reproducibly (`SEED=42`) via [`python/generate_raw_data.py`](python/generate_raw_data.py).
- **Files in `dataset/`**:
  - `raw_sales.csv`: `24,779` raw transactions containing intentional data quality issues (duplicates, mixed date formats, missing values, mismatched discount flags, negative quantities, >100% discounts, overlapping promo tags `PROMO-05|PROMO-06`, B2B bulk outliers, and zero-sales store-day gaps).
  - `cleaned_sales.csv`: `24,644` validated transactions enriched with `Date_Key`, `Is_Promotional`, `Is_Overlapping_Promo`, `Raw_Promotion_IDs`, `Unit_Cost`, `Gross_Profit`, and `Is_Outlier`.
  - `products.csv`: `24` products across `Electronics`, `Apparel`, `Home & Kitchen`, and `Groceries`.
  - `stores.csv`: `6` stores across Mumbai, New Delhi, Bengaluru, Pune, Hyderabad, and Jaipur.
  - `promotions.csv`: `8` valid campaigns (`PROMO-01`–`PROMO-08`) + `1` incomplete draft campaign (`PROMO-99`, missing `End_Date`).
  - `calendar.csv`: `365` days for FY 2025 (`2025-01-01` to `2025-12-31`).

Full column-level specification: [documentation/data_dictionary.md](documentation/data_dictionary.md)

---

## 5. Database Schema (Oracle Star Schema)

![Oracle Star Schema](diagrams/star_schema.png)

- **Central Fact Table**: `FACT_SALES` (`24,644` rows, PK `Transaction_ID`, FKs to all 4 dimensions, indexed on all dimension keys).
- **Dimension Tables**: `DIM_PRODUCT`, `DIM_STORE`, `DIM_PROMOTION` (includes `PROMO-00` sentinel for non-promotional joins), and `DIM_DATE`.
- **Oracle SQL Scripts (`sql/`)**:
  1. [`sql/01_create_tables.sql`](sql/01_create_tables.sql) — DDL with PKs, FKs, CHECK constraints, and indexes.
  2. [`sql/02_load_data.sql`](sql/02_load_data.sql) — Sentinel seeding, External Table & SQL*Loader `.ctl` templates, and post-load validation.
  3. [`sql/03_analysis_queries.sql`](sql/03_analysis_queries.sql) — 10 analytical queries (CTEs, `LAG`, `RANK`, `PERCENTILE_CONT`, `LISTAGG`, conditional aggregation).
  4. [`sql/04_create_views.sql`](sql/04_create_views.sql) — 6 Power BI views (`VW_SALES_ENRICHED`, `VW_PROMOTION_UPLIFT`, `VW_BEFORE_DURING_AFTER`, `VW_DAILY_STORE_PERFORMANCE`, `VW_ZERO_SALES_DAYS`, `VW_OVERLAPPING_PROMOTIONS`).

---

## 6. KPI Definitions & Methodology

- **Total Net Revenue**: $\sum (\text{Total\_Sales} - \text{Discount\_Amount})$ = **₹109,646,035.62** (`₹100,489,305.12` excluding 390 flagged outliers)
- **Revenue Uplift (%)**: $\frac{\text{Promo Avg Daily Revenue} - \text{Baseline Avg Daily Revenue}}{\text{Baseline Avg Daily Revenue}} \times 100$
- **Quantity Uplift (%)**: $\frac{\text{Promo Avg Daily Quantity} - \text{Baseline Avg Daily Quantity}}{\text{Baseline Avg Daily Quantity}} \times 100$
- **Baseline Rule**: Clean 21-day pre-promotion non-promotional window matched on `Target_Categories`, preserving zero-sales days in denominators and guarding against zero baselines (`NULLIF`).
- **Overlapping Promotions**: Deterministic primary attribution (`PROMO-06` for Electronics during Jun 18–25) prevents double-counting while retaining `Is_Overlapping_Promo = 1`.

Full formulas and edge-case rules: [documentation/kpi_definitions.md](documentation/kpi_definitions.md) | [documentation/methodology.md](documentation/methodology.md)

---

## 7. Python Implementation & Visual Analysis

Implemented in [`python/sales_analysis.ipynb`](python/sales_analysis.ipynb) (all 13 cells executed with saved outputs and plots):

| Campaign Uplift Comparison | Before / During / After Trajectory |
|---|---|
| ![Promo Uplift](diagrams/eda_promo_uplift.png) | ![Before During After](diagrams/eda_before_during_after.png) |

| Discount Tier Effectiveness | Monthly Revenue Trend |
|---|---|
| ![Discount Tiers](diagrams/eda_discount_effectiveness.png) | ![Monthly Trend](diagrams/eda_monthly_trend.png) |

---

## 8. Power BI Dashboard Architecture

> **Note on `.pbix` Deliverable**: Power BI Desktop was not available in the build environment, so a `.pbix` binary is intentionally omitted rather than fabricated. Complete production-ready specifications are provided in `powerbi/`.

- [`powerbi/dax_measures.dax`](powerbi/dax_measures.dax) — Complete DAX library (KPI cards, zero-baseline safe uplift, outlier sensitivity, time intelligence).
- [`powerbi/dashboard_specification.md`](powerbi/dashboard_specification.md) — 4-page layout (**Executive Overview**, **Promotion Performance**, **Sales Trend Analysis**, **Detailed Analysis**), synced slicers, hierarchies, custom tooltips, and drill-through.
- [`powerbi/oracle_connection_guide.md`](powerbi/oracle_connection_guide.md) — ODAC setup and Oracle view import steps.
- [`powerbi/theme.json`](powerbi/theme.json) — Corporate report theme JSON.

---

## 9. Key Findings (Validated FY 2025 Results)

1. **Top Promotion**: **Gadget Bonanza (`PROMO-06`)** (`19.21%` avg discount, Electronics) delivered **+157.03% revenue uplift** and **+183.65% quantity uplift**.
2. **Worst Promotion**: **Deep Summer Blowout (`PROMO-04`)** (`44.90%` avg discount) suffered **-10.13% revenue uplift** despite `+68.45%` unit uplift, compressing gross margin to **5.50%**.
3. **Optimal Discount Band**: **11%–20% (Moderate)** maximized basket net revenue (`₹4,503/tx`, `2.13 units/tx`) and gross profit (`₹4.11M`, `27.9%` margin).
4. **Best Responding Category & Store**: **Electronics** (`+82.99%` targeted promo lift) and **Mumbai Flagship Mall (`S01`)** (`+41.74%` promo-day lift, `21.51%` promo share) led all peers.
5. **Overlapping Campaigns**: `PROMO-05` & `PROMO-06` overlapped for **8 days** (`212` tx, `₹1,983,119.84`), diluting `PROMO-05` daily attributed revenue from `₹386,347/day` (isolated) to `₹165,457/day` (overlap).
6. **Post-Promo Dynamics**: `PROMO-07` (Groceries) dipped **-10.60%** post-campaign (pantry loading), whereas `PROMO-08` (Diwali, **+11.04%**) and `PROMO-01` (**+20.99%**) retained post-promo momentum.

Detailed reports: [reports/data_quality_report.pdf](reports/data_quality_report.pdf) | [reports/business_insights.pdf](reports/business_insights.pdf) | [reports/python_cleaning_report.pdf](reports/python_cleaning_report.pdf)

---

## 10. Setup & Execution Instructions

```bash
# 1. Clone repository & install Python dependencies
pip install -r requirements.txt

# 2. (Optional) Regenerate synthetic raw datasets
python python/generate_raw_data.py

# 3. Execute Python cleaning & EDA notebook
jupyter nbconvert --to notebook --execute --inplace python/sales_analysis.ipynb

# 4. Validate SQL parity locally against Python metrics
python python/validate_sql_parity.py

# 5. Regenerate diagrams and PDF reports
python python/generate_reports.py
```

For **Oracle Database**: execute `sql/01_create_tables.sql`, load CSVs via `sql/02_load_data.sql`, create Power BI views via `sql/04_create_views.sql`, and run `sql/03_analysis_queries.sql`.

---

## 11. Limitations & Future Improvements

- **Limitations**: Synthetic dataset; observational pre/post baseline captures seasonal association (e.g., October Diwali ramp-up) rather than strict randomized causal control.
- **Future Improvements**: Implement A/B holdout store testing or Difference-in-Differences (DiD) causal estimation, add customer-level RFM segmentation, and automate daily ETL refresh via Airflow/Oracle Scheduler.

---

## 12. Academic Demo & Viva Guide

See [documentation/demo_and_viva.md](documentation/demo_and_viva.md) for the complete 5–7 minute presentation script and viva Q&A.
