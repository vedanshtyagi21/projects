# Project Problem Statement — Discount and Promotion Impact Analysis

## 1. Business Context

Retailers routinely deploy price discounts, seasonal clearance sales, category flash deals, and storewide festivals to stimulate customer demand, clear inventory, and gain market share. However, offering discounts carries a direct financial cost: every percentage point discounted reduces per-unit realized revenue and compresses profit margins. In practice, management often evaluates campaigns solely by gross units moved or total sales during the promotional window, without comparing performance against an appropriate non-promotional baseline.

Without rigorous uplift measurement, businesses risk:
- **Revenue & Margin Erosion**: Deep discounts (e.g., 40%+) may raise unit volume while decreasing net daily revenue below what would have been earned at regular prices.
- **Pantry Loading / Post-Promo Hangover**: Customers pull forward future purchases into the discount window, causing depressed sales immediately after the campaign ends.
- **Campaign Overlap & Cannibalization**: Concurrent promotions compete for the same customer wallet and risk double-counting attribution in reporting systems.
- **Misallocated Marketing Spend**: Uniform discounts applied across stores or categories with vastly different price elasticities waste promotional budget.

## 2. Project Objectives

This end-to-end analytics project evaluates the true impact of discounts and promotional campaigns across FY 2025 (24,779 raw transactions across 6 stores and 24 products) using **Python**, **Oracle SQL**, and **Power BI**. Specifically, the analysis answers:

1. **Do promotions actually increase net revenue and unit volume** relative to comparable non-promotional baseline periods?
2. **Which promotional campaigns generate the highest and lowest revenue and quantity uplift?**
3. **Do higher discount percentages always produce better business performance**, or is there a diminishing/negative return beyond an optimal discount threshold?
4. **Which product categories and store formats respond most strongly to promotions?**
5. **How do overlapping promotions affect sales**, and how can transactions be attributed deterministically without double-counting?
6. **How do sales behave before, during, and after promotions** (pre-promo baseline, promotional spike, and post-promo halo or hangover)?
7. **How should zero-sales days and bulk-order outliers be handled** so executive KPIs remain accurate and auditable?

## 3. End-to-End Architecture

```text
raw_sales.csv + Reference CSVs (products, stores, promotions, calendar)
        │
        ▼  [Phase 2: Python — Pandas, NumPy, Matplotlib, Seaborn]
   Data Cleaning, Quality Auditing, Outlier & Overlap Tagging, EDA
        │
        ├──► cleaned_sales.csv + python_cleaning_report.pdf
        ▼  [Phase 4: Oracle Database — Star Schema DDL, Loader, Views]
   DIM_PRODUCT, DIM_STORE, DIM_PROMOTION, DIM_DATE, FACT_SALES
        │
        ▼  [Phase 4 Validation: SQL Analytical Queries & Views]
   10 Core Analytical Queries + Power BI Semantic Views (100% Parity with Python)
        │
        ▼  [Phase 5–7: Power BI & Executive Reporting]
   4-Page Dashboard Model & DAX + data_quality_report.pdf + business_insights.pdf
```
